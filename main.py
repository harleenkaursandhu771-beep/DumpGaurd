"""
DumpGuard — C&D Waste Monitoring System
FastAPI Backend Application

Run with: uvicorn main:app --reload
"""

import sys
import io

# Fix Windows console encoding for emoji/unicode characters
if sys.stdout and sys.stdout.encoding != 'utf-8':
    try:
        sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8', errors='replace')
    except Exception:
        pass
if sys.stderr and sys.stderr.encoding != 'utf-8':
    try:
        sys.stderr = io.TextIOWrapper(sys.stderr.buffer, encoding='utf-8', errors='replace')
    except Exception:
        pass

import os
import datetime
from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse, JSONResponse
from pydantic import BaseModel
from starlette.middleware.base import BaseHTTPMiddleware
from dotenv import load_dotenv

load_dotenv()

app = FastAPI(
    title="DumpGuard API",
    description="Construction & Demolition Waste Monitoring System for Bengaluru",
    version="1.0.0"
)

# CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=[os.getenv("CORS_ORIGIN", "*")],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Static files
os.makedirs("static", exist_ok=True)
os.makedirs("uploads", exist_ok=True)
app.mount("/static", StaticFiles(directory="static"), name="static")
app.mount("/uploads", StaticFiles(directory="uploads"), name="uploads")

# Import and include route modules
from routes.dumps import router as dumps_router
from routes.contractors import router as contractors_router
from routes.facilities import router as facilities_router
from routes.violations import router as violations_router
from routes.citizen import router as citizen_router
from routes.trucks import router as trucks_router

app.include_router(dumps_router, prefix="/api", tags=["Dumps"])
app.include_router(contractors_router, prefix="/api", tags=["Contractors"])
app.include_router(facilities_router, prefix="/api", tags=["Facilities"])
app.include_router(violations_router, prefix="/api", tags=["Violations"])
app.include_router(citizen_router, prefix="/api", tags=["Citizen"])
app.include_router(trucks_router, prefix="/api", tags=["Trucks"])


class SupabaseAuthMiddleware(BaseHTTPMiddleware):
    """Validate Supabase Auth Bearer tokens on protected endpoints."""

    async def dispatch(self, request: Request, call_next):
        from supabase_config import DEMO_MODE

        path = request.url.path
        method = request.method.upper()
        public_routes = {
            ("GET", "/api/health"),
            ("POST", "/api/citizen/report"),
            ("GET", "/api/heatmap"),
            ("GET", "/"),
            ("GET", "/app"),
            ("GET", "/payment-demo"),
            ("GET", "/api/system/status"),
            ("GET", "/api/alerts"),
            ("POST", "/api/auth/login"),
            ("POST", "/api/auth/signup"),
            ("GET", "/api/auth/me"),
        }
        # Also allow permit PDF downloads without auth
        if path.startswith("/api/permit/") and path.endswith("/download"):
            return await call_next(request)
        if (
            path.startswith("/static")
            or path.startswith("/uploads")
            or path.startswith("/api/qr/")
            or path in ("/favicon.ico", "/docs", "/openapi.json", "/redoc")
            or (method, path) in public_routes
        ):
            return await call_next(request)

        # Keep demo mode usable for offline demos.
        if DEMO_MODE:
            return await call_next(request)

        header = request.headers.get("Authorization", "")
        if not header.startswith("Bearer "):
            return JSONResponse(status_code=401, content={"success": False, "data": None, "error": "Missing Bearer token"})

        token = header.split(" ", 1)[1].strip()
        try:
            from supabase_config import supabase_auth_get_user

            user = supabase_auth_get_user(token)
            request.state.user = user
            return await call_next(request)
        except Exception as e:
            return JSONResponse(status_code=401, content={"success": False, "data": None, "error": str(e)})


app.add_middleware(SupabaseAuthMiddleware)





class EmailPasswordAuthRequest(BaseModel):
    email: str
    password: str


@app.post("/api/auth/login")
async def auth_login(payload: EmailPasswordAuthRequest):
    try:
        from supabase_config import supabase_auth_login, DEMO_MODE
        
        email = payload.email.strip().lower()
        password = payload.password
        
        if DEMO_MODE:
            # Bypass for local demo using .env credentials
            import os
            demo_accounts = {
                os.getenv("AUTH_GOV_ID", "gov"): os.getenv("AUTH_GOV_PASSWORD", "gov123"),
                os.getenv("AUTH_COMPANY_ID", "company"): os.getenv("AUTH_COMPANY_PASSWORD", "company123"),
                os.getenv("AUTH_PUBLIC_ID", "public"): os.getenv("AUTH_PUBLIC_PASSWORD", "public123"),
                "test@dumpguard.com": "TestPass123!",
                # Email-format demo accounts for easy demo login
                "gov@dumpguard.com": "gov123",
                "company@dumpguard.com": "company123",
                "public@dumpguard.com": "public123",
                "admin@dumpguard.com": "admin123",
            }
            if email in demo_accounts and password == demo_accounts[email]:
                # Infer role from email for demo convenience
                demo_role = "public"
                if "gov" in email or "admin" in email:
                    demo_role = "gov"
                elif "company" in email:
                    demo_role = "company"
                return {
                    "success": True,
                    "data": {
                        "access_token": "demo-token-12345",
                        "refresh_token": "demo-refresh-12345",
                        "user": {"email": email, "id": "demo-user-123", "role": demo_role}
                    },
                    "error": None
                }

        session = supabase_auth_login(email, password)
        return {
            "success": True,
            "data": {
                "access_token": session.get("access_token"),
                "refresh_token": session.get("refresh_token"),
                "user": session.get("user"),
            },
            "error": None,
        }
    except Exception as e:
        return {"success": False, "data": None, "error": str(e)}


@app.post("/api/auth/signup")
async def auth_signup(payload: EmailPasswordAuthRequest):
    try:
        from supabase_config import supabase_auth_signup

        result = supabase_auth_signup(payload.email.strip(), payload.password)
        # Depending on Supabase settings, this may return user only (email confirmation on),
        # or include a session object. We return whatever we have.
        data = {
            "access_token": result.get("access_token") or (result.get("session") or {}).get("access_token"),
            "refresh_token": result.get("refresh_token") or (result.get("session") or {}).get("refresh_token"),
            "user": result.get("user") or (result.get("session") or {}).get("user"),
            "raw": result,
        }
        return {"success": True, "data": data, "error": None}
    except Exception as e:
        return {"success": False, "data": None, "error": str(e)}


@app.get("/api/auth/me")
async def auth_me(request: Request):
    try:
        header = request.headers.get("Authorization", "")
        if not header.startswith("Bearer "):
            return {"success": False, "data": None, "error": "Unauthorized"}
        token = header.split(" ", 1)[1].strip()
        from supabase_config import supabase_auth_get_user

        user = supabase_auth_get_user(token)
        return {"success": True, "data": user, "error": None}
    except Exception as e:
        return {"success": False, "data": None, "error": str(e)}


# ─── Dashboard Stats ───────────────────────────────────────────────────────────

@app.get("/api/dashboard/stats")
async def get_dashboard_stats():
    """Get summary counts for dashboard stat cards."""
    try:
        from supabase_config import db
        from utils.stats_counter import get_stats_counter

        stats = get_stats_counter(db)
        if stats is None:
            # Fallback path only if counter doc is missing.
            dumps = list(db.collection("dumps").stream())
            contractors = list(db.collection("contractors").stream())
            violations = list(db.collection("violations").stream())
            facilities = list(db.collection("facilities").stream())
            citizen_reports = list(db.collection("citizen_reports").stream())
            permits = list(db.collection("permits").stream())

            total_dumps = len(dumps)
            pending_dumps = sum(1 for d in dumps if d.to_dict().get("status") == "pending")
            resolved_dumps = sum(1 for d in dumps if d.to_dict().get("status") == "resolved")
            severe_dumps = sum(1 for d in dumps if d.to_dict().get("severity") == "severe")
            moderate_dumps = sum(1 for d in dumps if d.to_dict().get("severity") == "moderate")
            minor_dumps = sum(1 for d in dumps if d.to_dict().get("severity") == "minor")
            total_violations = len(violations)
            total_penalties = sum(v.to_dict().get("penalty_amount", 0) for v in violations)
            paid_violations = sum(1 for v in violations if v.to_dict().get("status") == "paid")
            total_facilities = len(facilities)
            total_capacity = sum(f.to_dict().get("capacity_total_tonnes", 0) for f in facilities)
            used_capacity = sum(f.to_dict().get("capacity_used_tonnes", 0) for f in facilities)
            contractors_total = len(contractors)
            citizen_total = len(citizen_reports)
            citizen_pending = sum(1 for r in citizen_reports if r.to_dict().get("status") == "pending")
            permits_total = len(permits)
            permits_active = sum(1 for p in permits if not p.to_dict().get("disposal_confirmed", False))
        else:
            total_dumps = int(stats.get("dumps.total", 0))
            pending_dumps = int(stats.get("dumps.pending", 0))
            resolved_dumps = int(stats.get("dumps.resolved", 0))
            severe_dumps = int(stats.get("dumps.severe", 0))
            moderate_dumps = int(stats.get("dumps.moderate", 0))
            minor_dumps = int(stats.get("dumps.minor", 0))
            # Always compute violation totals from actual data to prevent counter drift
            violations = list(db.collection("violations").stream())
            total_violations = len(violations)
            total_penalties = sum(v.to_dict().get("penalty_amount", 0) for v in violations)
            paid_violations = sum(1 for v in violations if v.to_dict().get("status") == "paid")
            total_facilities = int(stats.get("facilities.total", 0))
            total_capacity = float(stats.get("facilities.capacity_total_tonnes", 0))
            used_capacity = float(stats.get("facilities.capacity_used_tonnes", 0))
            contractors_total = int(stats.get("contractors.total", 0))
            citizen_total = int(stats.get("citizen_reports.total", 0))
            citizen_pending = int(stats.get("citizen_reports.pending", 0))
            permits_total = int(stats.get("permits.total", 0))
            permits_active = int(stats.get("permits.active", 0))

        return {
            "success": True,
            "data": {
                "dumps": {
                    "total": total_dumps,
                    "pending": pending_dumps,
                    "resolved": resolved_dumps,
                    "severe": severe_dumps,
                    "moderate": moderate_dumps,
                    "minor": minor_dumps
                },
                "contractors": {
                    "total": contractors_total
                },
                "violations": {
                    "total": total_violations,
                    "total_penalties": total_penalties,
                    "paid": paid_violations
                },
                "facilities": {
                    "total": total_facilities,
                    "capacity_total_tonnes": total_capacity,
                    "capacity_used_tonnes": used_capacity,
                    "utilization_percent": round((used_capacity / total_capacity * 100), 1) if total_capacity > 0 else 0
                },
                "citizen_reports": {
                    "total": citizen_total,
                    "pending": citizen_pending
                },
                "permits": {
                    "total": permits_total,
                    "active": permits_active
                }
            },
            "error": None
        }

    except Exception as e:
        print(f"❌ Dashboard stats error: {str(e)}")
        return {
            "success": False,
            "data": None,
            "error": str(e)
        }


# ─── Heatmap ────────────────────────────────────────────────────────────────────

@app.get("/api/heatmap")
async def get_heatmap():
    """Get GeoJSON of all dump locations with severity for heatmap rendering."""
    try:
        from supabase_config import db
        from utils.heatmap import dumps_to_geojson

        docs = db.collection("dumps").stream()
        dumps = [doc.to_dict() for doc in docs]

        geojson = dumps_to_geojson(dumps)

        return {
            "success": True,
            "data": geojson,
            "error": None
        }

    except Exception as e:
        print(f"❌ Heatmap error: {str(e)}")
        return {
            "success": False,
            "data": None,
            "error": str(e)
        }


# ─── Serve Frontend ─────────────────────────────────────────────────────────

@app.get("/")
async def serve_home():
    """Serve the index.html landing/home page."""
    response = FileResponse("frontend/index.html")
    response.headers["Cache-Control"] = "no-cache, no-store, must-revalidate"
    response.headers["Pragma"] = "no-cache"
    response.headers["Expires"] = "0"
    return response


@app.get("/app")
async def serve_app():
    """Serve the dg.html dashboard/login frontend."""
    response = FileResponse("frontend/dg.html")
    response.headers["Cache-Control"] = "no-cache, no-store, must-revalidate"
    response.headers["Pragma"] = "no-cache"
    response.headers["Expires"] = "0"
    return response


@app.get("/test")
async def test_page():
    """Simple test page to verify browser rendering."""
    return JSONResponse(content={"status": "working", "message": "If you can see this, the server is fine. Go to / for the app."})


# ─── Facility Slot Booking ───────────────────────────────────────────────────────

class BookSlotRequest(BaseModel):
    facility_id: str
    facility_name: str = ""
    contractor_id: str = ""


@app.post("/api/facility/book-slot")
async def book_slot(payload: BookSlotRequest):
    """Book a docking port slot at a facility."""
    try:
        import uuid
        from supabase_config import db

        booking_id = str(uuid.uuid4())
        booking = {
            "booking_id": booking_id,
            "facility_id": payload.facility_id,
            "facility_name": payload.facility_name,
            "contractor_id": payload.contractor_id,
            "booked_at": datetime.datetime.now().isoformat(),
            "status": "confirmed",
        }
        db.collection("bookings").document(booking_id).set(booking)
        print(f"Slot booked: {booking_id} at {payload.facility_name}")
        return {"success": True, "data": booking, "error": None}
    except Exception as e:
        return {"success": False, "data": None, "error": str(e)}


# ─── QR Record Lookup ────────────────────────────────────────────────────────────

@app.get("/api/qr/{record_id}")
async def qr_lookup(record_id: str):
    """Fetch data for a QR-linked record (dump, contractor, or permit)."""
    try:
        from supabase_config import db

        # Try dumps first
        doc = db.collection("dumps").document(record_id).get()
        if doc.exists:
            return {"success": True, "data": {"type": "dump", "record": doc.to_dict()}, "error": None}

        # Try contractors
        doc = db.collection("contractors").document(record_id).get()
        if doc.exists:
            return {"success": True, "data": {"type": "contractor", "record": doc.to_dict()}, "error": None}

        # Try permits
        doc = db.collection("permits").document(record_id).get()
        if doc.exists:
            return {"success": True, "data": {"type": "permit", "record": doc.to_dict()}, "error": None}

        return {"success": False, "data": None, "error": "Record not found"}
    except Exception as e:
        return {"success": False, "data": None, "error": str(e)}


# ─── Payment Demo ────────────────────────────────────────────────────────────────

@app.get("/payment-demo")
async def payment_demo():
    """Simple payment demo page."""
    from fastapi.responses import HTMLResponse
    html = """
    <!DOCTYPE html>
    <html lang="en">
    <head>
        <meta charset="UTF-8">
        <meta name="viewport" content="width=device-width, initial-scale=1.0">
        <title>Payment Demo | DumpGuard</title>
        <link rel="stylesheet" href="https://cdnjs.cloudflare.com/ajax/libs/font-awesome/6.4.0/css/all.min.css">
        <style>
            @import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;600;700;800&display=swap');
            * { margin: 0; padding: 0; box-sizing: border-box; }
            body { font-family: 'Inter', sans-serif; background: #0f172a; color: white;
                   display: flex; align-items: center; justify-content: center; min-height: 100vh; }
            .card { background: rgba(255,255,255,0.05); backdrop-filter: blur(20px);
                    border: 1px solid rgba(255,255,255,0.1); border-radius: 32px;
                    padding: 48px; max-width: 480px; width: 90%; text-align: center;
                    box-shadow: 0 25px 50px rgba(0,0,0,0.4); }
            .icon { width: 80px; height: 80px; background: #5FA46A; border-radius: 24px;
                    display: flex; align-items: center; justify-content: center;
                    margin: 0 auto 24px; font-size: 36px; }
            h1 { font-size: 24px; font-weight: 800; margin-bottom: 8px; }
            .badge { display: inline-block; background: rgba(245,158,11,0.2); color: #f59e0b;
                     padding: 4px 12px; border-radius: 8px; font-size: 11px; font-weight: 700;
                     text-transform: uppercase; letter-spacing: 0.1em; margin-bottom: 24px; }
            p { color: #94a3b8; font-size: 14px; line-height: 1.7; margin-bottom: 32px; }
            .btn { display: inline-block; padding: 14px 32px; background: #5FA46A;
                   color: white; border: none; border-radius: 16px; font-weight: 700;
                   font-size: 14px; cursor: pointer; text-decoration: none;
                   transition: background 0.2s; }
            .btn:hover { background: #4b8a56; }
        </style>
    </head>
    <body>
        <div class="card">
            <div class="icon"><i class="fa-solid fa-credit-card"></i></div>
            <h1>Payment Gateway</h1>
            <span class="badge">Demo Mode</span>
            <p>This is a demonstration payment page. In production, this would connect to
               a real payment gateway (Razorpay, Stripe, etc.) to process penalty payments
               from contractors.</p>
            <a href="/" class="btn"><i class="fa-solid fa-arrow-left" style="margin-right:8px"></i>Back to Dashboard</a>
        </div>
    </body>
    </html>
    """
    return HTMLResponse(content=html)

# ─── Cleanup / Reset Violations ──────────────────────────────────────────────

@app.post("/api/admin/cleanup-violations")
async def cleanup_violations():
    """Remove duplicate test violations, keep only 3 realistic ones, and refresh stats."""
    try:
        from supabase_config import db

        # Delete ALL existing violations
        all_violations = list(db.collection("violations").stream())
        for v in all_violations:
            vid = v.to_dict().get("violation_id", v.id)
            # Delete via Supabase REST
            try:
                import requests as req
                from supabase_config import SUPABASE_URL, SUPABASE_KEY
                req.delete(
                    f"{SUPABASE_URL}/rest/v1/violations",
                    headers={
                        "apikey": SUPABASE_KEY,
                        "Authorization": f"Bearer {SUPABASE_KEY}",
                    },
                    params={"violation_id": f"eq.{vid}"},
                    timeout=10,
                )
            except Exception:
                pass

        # Re-seed 3 clean violations with realistic penalties
        import uuid
        clean_violations = [
            {
                "violation_id": str(uuid.uuid4()),
                "contractor_id": "contractor-001",
                "dump_id": "",
                "permit_id": "",
                "violation_type": "disposal_weight_mismatch",
                "penalty_amount": 10000,
                "notice_pdf_url": "",
                "issued_at": "2026-03-12T10:00:00",
                "status": "issued"
            },
            {
                "violation_id": str(uuid.uuid4()),
                "contractor_id": "contractor-003",
                "dump_id": "",
                "permit_id": "",
                "violation_type": "illegal_dumping",
                "penalty_amount": 50000,
                "notice_pdf_url": "",
                "issued_at": "2026-03-20T15:30:00",
                "status": "disputed"
            },
            {
                "violation_id": str(uuid.uuid4()),
                "contractor_id": "contractor-003",
                "dump_id": "",
                "permit_id": "",
                "violation_type": "disposal_weight_mismatch",
                "penalty_amount": 10000,
                "notice_pdf_url": "",
                "issued_at": "2026-03-28T09:00:00",
                "status": "paid"
            }
        ]

        for v in clean_violations:
            db.collection("violations").document(v["violation_id"]).set(v)

        # Refresh the stats counter with accurate values
        total_penalty = sum(v["penalty_amount"] for v in clean_violations)
        from utils.stats_counter import _stats_ref
        ref = _stats_ref(db)
        snap = ref.get()
        current = snap.to_dict() if snap.exists else {"counter_name": "stats_counter"}
        current["violations.total"] = len(clean_violations)
        current["violations.total_penalties"] = total_penalty
        current["violations.paid"] = sum(1 for v in clean_violations if v["status"] == "paid")
        ref.set(current, merge=True)

        return {
            "success": True,
            "data": {
                "deleted": len(all_violations),
                "re_seeded": len(clean_violations),
                "total_penalties": total_penalty
            },
            "error": None
        }
    except Exception as e:
        return {"success": False, "data": None, "error": str(e)}


# ─── Health Check ────────────────────────────────────────────────────────────────

@app.get("/api/health")
async def health_check():
    return {"status": "ok", "service": "DumpGuard API v1.0.0"}


@app.get("/api/system/status")
async def system_status():
    """Expose runtime mode so UI can show live/demo badge."""
    try:
        from supabase_config import DEMO_MODE
        return {
            "success": True,
            "data": {
                "mode": "demo" if DEMO_MODE else "live",
                "using_supabase": not DEMO_MODE
            },
            "error": None
        }
    except Exception as e:
        return {"success": False, "data": None, "error": str(e)}


@app.get("/api/alerts")
async def get_alerts(resolved: bool = False):
    try:
        from supabase_config import db
        try:
            query = db.collection("alerts").where("resolved", "==", resolved).order_by(
                "created_at", direction="desc"
            ).limit(50)
            alerts = [doc.to_dict() for doc in query.stream()]
        except Exception as idx_err:
            # Composite index may not exist yet — fall back to unordered query
            if "index" in str(idx_err).lower() or "FAILED_PRECONDITION" in str(idx_err):
                print(f"⚠️ Alerts index missing, using fallback query: {idx_err}")
                query = db.collection("alerts").where("resolved", "==", resolved).limit(50)
                alerts = [doc.to_dict() for doc in query.stream()]
            else:
                raise
        return {"success": True, "data": alerts, "error": None}
    except Exception as e:
        return {"success": True, "data": [], "error": None}  # graceful empty response


print("🏗️  DumpGuard API starting...")


if __name__ == "__main__":
    import uvicorn

    port = 8000

    print(f"📍 Docs available at: http://localhost:{port}/docs")
    print(f"🌐 Frontend at: http://localhost:{port}/")

    uvicorn.run("main:app", host="0.0.0.0", port=port, reload=False)
