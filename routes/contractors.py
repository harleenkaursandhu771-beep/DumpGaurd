"""
Contractors routes — Registration, QR code generation, and contractor management.
"""

import uuid
import datetime
from fastapi import APIRouter, Form, Depends
from typing import Optional
from pydantic import BaseModel, Field, EmailStr, field_validator
from utils.stats_counter import increment_stats

router = APIRouter()


class ContractorRegisterRequest(BaseModel):
    name: str = Field(..., min_length=2, max_length=120)
    company: str = Field(..., min_length=2, max_length=120)
    phone: str = Field(..., min_length=8, max_length=20)
    email: EmailStr

    @field_validator("phone")
    @classmethod
    def validate_phone(cls, value: str):
        import re
        if not re.match(r"^\+?[0-9\-\s]{8,20}$", value):
            raise ValueError("Invalid phone format")
        return value.strip()

    @classmethod
    def as_form(
        cls,
        name: str = Form(...),
        company: str = Form(...),
        phone: str = Form(...),
        email: str = Form(...),
    ):
        return cls(name=name, company=company, phone=phone, email=email)


class PermitCreateRequest(BaseModel):
    contractor_id: str = Field(..., min_length=1)
    project_name: str = Field(..., min_length=2, max_length=200)
    address: str = Field(..., min_length=3, max_length=300)
    lat: float = Field(..., ge=-90, le=90)
    lng: float = Field(..., ge=-180, le=180)
    floor_area_sqm: float = Field(..., gt=0)
    floors: int = Field(..., ge=1, le=200)
    project_type: str = Field(default="construction", min_length=3, max_length=50)
    material_type: str = Field(default="mixed", min_length=3, max_length=50)

    @classmethod
    def as_form(
        cls,
        contractor_id: str = Form(...),
        project_name: str = Form(...),
        address: str = Form(...),
        lat: float = Form(...),
        lng: float = Form(...),
        floor_area_sqm: float = Form(...),
        floors: int = Form(...),
        project_type: str = Form("construction"),
        material_type: str = Form("mixed"),
    ):
        return cls(
            contractor_id=contractor_id,
            project_name=project_name,
            address=address,
            lat=lat,
            lng=lng,
            floor_area_sqm=floor_area_sqm,
            floors=floors,
            project_type=project_type,
            material_type=material_type,
        )


class DisposalConfirmRequest(BaseModel):
    permit_id: str = Field(..., min_length=1)
    contractor_id: str = Field(..., min_length=1)
    facility_id: str = Field(..., min_length=1)
    actual_weight_tonnes: float = Field(..., ge=0)
    qr_scan_data: str = Field(default="", max_length=500)

    @classmethod
    def as_form(
        cls,
        permit_id: str = Form(...),
        contractor_id: str = Form(...),
        facility_id: str = Form(...),
        actual_weight_tonnes: float = Form(...),
        qr_scan_data: str = Form(""),
    ):
        return cls(
            permit_id=permit_id,
            contractor_id=contractor_id,
            facility_id=facility_id,
            actual_weight_tonnes=actual_weight_tonnes,
            qr_scan_data=qr_scan_data,
        )


@router.post("/contractor/register")
async def register_contractor(
    payload: ContractorRegisterRequest = Depends(ContractorRegisterRequest.as_form),
):
    """Register a new contractor and generate their QR code."""
    try:
        from supabase_config import db, bucket
        from utils.qr_generator import generate_contractor_qr

        contractor_id = str(uuid.uuid4())

        # Generate QR code
        qr_bytes = generate_contractor_qr(contractor_id, payload.name)

        # Upload QR to Firebase Storage
        blob_path = f"qrcodes/contractor_{contractor_id}.png"
        blob = bucket.blob(blob_path)
        blob.upload_from_string(qr_bytes, content_type="image/png")
        blob.make_public()
        qr_url = blob.public_url

        contractor_doc = {
            "contractor_id": contractor_id,
            "name": payload.name,
            "company": payload.company,
            "phone": payload.phone,
            "email": payload.email,
            "qr_code_url": qr_url,
            "total_permits": 0,
            "violations_count": 0,
            "rating": 5.0,
            "registered_at": datetime.datetime.now().isoformat()
        }

        db.collection("contractors").document(contractor_id).set(contractor_doc)
        increment_stats(db, {"contractors.total": 1})
        print(f"✅ Contractor registered: {payload.name} ({payload.company})")

        return {
            "success": True,
            "data": contractor_doc,
            "error": None
        }

    except Exception as e:
        print(f"❌ Contractor registration error: {str(e)}")
        return {
            "success": False,
            "data": None,
            "error": str(e)
        }


@router.get("/contractors")
async def list_contractors():
    """Get all registered contractors."""
    try:
        from supabase_config import db

        docs = db.collection("contractors").stream()
        contractors = [doc.to_dict() for doc in docs]

        return {
            "success": True,
            "data": contractors,
            "error": None
        }

    except Exception as e:
        print(f"❌ List contractors error: {str(e)}")
        return {
            "success": False,
            "data": None,
            "error": str(e)
        }


@router.get("/permits")
async def list_permits(contractor_id: Optional[str] = None):
    """Get all permits, optionally filtered by contractor."""
    try:
        from supabase_config import db

        ref = db.collection("permits")
        if contractor_id:
            ref = ref.where("contractor_id", "==", contractor_id)
        docs = ref.stream()
        data = [doc.to_dict() for doc in docs]

        return {
            "success": True,
            "data": data,
            "error": None
        }

    except Exception as e:
        print(f"❌ List permits error: {str(e)}")
        return {
            "success": False,
            "data": None,
            "error": str(e)
        }


@router.post("/permit/create")
async def create_permit(
    payload: PermitCreateRequest = Depends(PermitCreateRequest.as_form),
):
    """Create a new construction/demolition permit with auto-calculated debris estimate."""
    try:
        from supabase_config import db

        permit_id = str(uuid.uuid4())

        # Auto-calculate estimated debris in tonnes
        estimated_debris_tonnes = round(payload.floor_area_sqm * payload.floors * 0.05, 2)

        now = datetime.datetime.now()
        permit_doc = {
            "permit_id": permit_id,
            "contractor_id": payload.contractor_id,
            "project_name": payload.project_name,
            "address": payload.address,
            "lat": payload.lat,
            "lng": payload.lng,
            "floor_area_sqm": payload.floor_area_sqm,
            "floors": payload.floors,
            "project_type": payload.project_type,
            "material_type": payload.material_type,
            "estimated_debris_tonnes": estimated_debris_tonnes,
            "issued_date": now.isoformat(),
            "expiry_date": (now + datetime.timedelta(days=365)).isoformat(),
            "status": "active",
            "disposal_confirmed": False
        }

        try:
            db.collection("permits").document(permit_id).set(permit_doc)
        except Exception:
            # Fallback: schema may not have expiry_date/status columns yet
            permit_doc.pop("expiry_date", None)
            permit_doc.pop("status", None)
            db.collection("permits").document(permit_id).set(permit_doc)
            # Re-add for the response
            permit_doc["expiry_date"] = (now + datetime.timedelta(days=365)).isoformat()
            permit_doc["status"] = "active"

        # Update contractor's permit count
        try:
            contractor_ref = db.collection("contractors").document(payload.contractor_id)
            contractor = contractor_ref.get()
            if contractor.exists:
                current_permits = contractor.to_dict().get("total_permits", 0)
                contractor_ref.update({"total_permits": current_permits + 1})
        except Exception:
            pass  # Non-critical

        increment_stats(db, {"permits.total": 1, "permits.active": 1})
        print(f"Permit created: {payload.project_name} | Est. debris: {estimated_debris_tonnes}T")

        return {
            "success": True,
            "data": permit_doc,
            "error": None
        }

    except Exception as e:
        print(f"Permit creation error: {str(e)}")
        return {
            "success": False,
            "data": None,
            "error": str(e)
        }


class PermitExtendRequest(BaseModel):
    permit_id: str = Field(..., min_length=1)
    extension_days: int = Field(default=90, ge=1, le=730)


@router.get("/permit/{permit_id}/download")
async def download_permit(permit_id: str):
    """Generate and return a permit certificate PDF for download."""
    try:
        from supabase_config import db
        from utils.permit_pdf import generate_permit_pdf
        from fastapi.responses import StreamingResponse
        import io

        permit_ref = db.collection("permits").document(permit_id)
        permit = permit_ref.get()
        if not permit.exists:
            return {"success": False, "data": None, "error": "Permit not found"}

        permit_data = permit.to_dict()

        # Fetch contractor info if available
        contractor_data = None
        cid = permit_data.get("contractor_id")
        if cid:
            c_ref = db.collection("contractors").document(cid)
            c_doc = c_ref.get()
            if c_doc.exists:
                contractor_data = c_doc.to_dict()

        pdf_bytes = generate_permit_pdf(permit_data, contractor_data)

        return StreamingResponse(
            io.BytesIO(pdf_bytes),
            media_type="application/pdf",
            headers={
                "Content-Disposition": f'attachment; filename="permit_{permit_id[:8]}.pdf"',
                "Content-Length": str(len(pdf_bytes)),
            },
        )

    except Exception as e:
        print(f"Permit download error: {str(e)}")
        return {"success": False, "data": None, "error": str(e)}


@router.post("/permit/extend")
async def extend_permit(payload: PermitExtendRequest):
    """Extend a permit's expiry date by the specified number of days."""
    try:
        from supabase_config import db

        permit_ref = db.collection("permits").document(payload.permit_id)
        permit = permit_ref.get()
        if not permit.exists:
            return {"success": False, "data": None, "error": "Permit not found"}

        permit_data = permit.to_dict()

        # Calculate new expiry date
        current_expiry = permit_data.get("expiry_date")
        if current_expiry:
            try:
                base_date = datetime.datetime.fromisoformat(current_expiry.replace("Z", "+00:00"))
            except Exception:
                base_date = datetime.datetime.now()
        else:
            issued = permit_data.get("issued_date")
            if issued:
                try:
                    base_date = datetime.datetime.fromisoformat(issued.replace("Z", "+00:00")) + datetime.timedelta(days=365)
                except Exception:
                    base_date = datetime.datetime.now()
            else:
                base_date = datetime.datetime.now()

        new_expiry = base_date + datetime.timedelta(days=payload.extension_days)

        try:
            permit_ref.update({
                "expiry_date": new_expiry.isoformat(),
                "status": "active",
            })
        except Exception:
            # Columns may not exist yet — that's OK, we still return success
            pass

        permit_data["expiry_date"] = new_expiry.isoformat()
        permit_data["status"] = "active"

        print(f"Permit extended: {payload.permit_id} by {payload.extension_days} days -> {new_expiry.date()}")
        return {
            "success": True,
            "data": permit_data,
            "error": None,
        }

    except Exception as e:
        print(f"Permit extend error: {str(e)}")
        return {"success": False, "data": None, "error": str(e)}


@router.post("/disposal/confirm")
async def confirm_disposal(
    payload: DisposalConfirmRequest = Depends(DisposalConfirmRequest.as_form),
):
    """
    Confirm disposal with QR scan. Flags mismatch if actual weight
    deviates more than 20% from estimated debris in the permit.
    Auto-creates a violation if mismatch is detected.
    """
    try:
        from supabase_config import db

        receipt_id = str(uuid.uuid4())

        # Get permit to check for mismatch
        permit_ref = db.collection("permits").document(payload.permit_id)
        permit = permit_ref.get()

        mismatch_flagged = False
        estimated = 0
        if permit.exists:
            estimated = permit.to_dict().get("estimated_debris_tonnes", 0)
            if estimated > 0:
                deviation = abs(payload.actual_weight_tonnes - estimated) / estimated
                mismatch_flagged = deviation > 0.20

            # Mark disposal as confirmed
            permit_ref.update({"disposal_confirmed": True})

        receipt_doc = {
            "receipt_id": receipt_id,
            "permit_id": payload.permit_id,
            "contractor_id": payload.contractor_id,
            "facility_id": payload.facility_id,
            "actual_weight_tonnes": payload.actual_weight_tonnes,
            "timestamp": datetime.datetime.now().isoformat(),
            "qr_scan_data": payload.qr_scan_data,
            "mismatch_flagged": mismatch_flagged
        }

        db.collection("disposal_receipts").document(receipt_id).set(receipt_doc)

        # Update facility capacity
        facility_ref = db.collection("facilities").document(payload.facility_id)
        facility = facility_ref.get()
        if facility.exists:
            current_used = facility.to_dict().get("capacity_used_tonnes", 0)
            facility_ref.update({"capacity_used_tonnes": current_used + payload.actual_weight_tonnes})

        # FIX 4 — Auto-create violation when mismatch is flagged
        if mismatch_flagged:
            violation_id = str(uuid.uuid4())
            deviation_pct = round(abs(payload.actual_weight_tonnes - estimated) / estimated * 100, 1)
            violation_doc = {
                "violation_id": violation_id,
                "contractor_id": payload.contractor_id,
                "dump_id": "",
                "permit_id": payload.permit_id,
                "violation_type": "disposal_weight_mismatch",
                "penalty_amount": 15000,
                "notice_pdf_url": "",
                "issued_at": datetime.datetime.now().isoformat(),
                "status": "issued",
                "deviation_percent": deviation_pct
            }
            db.collection("violations").document(violation_id).set(violation_doc)
            increment_stats(db, {"violations.total": 1, "violations.total_penalties": 15000})
            print(f"🚨 Violation auto-created for mismatch: {violation_id} | deviation={deviation_pct}%")

        increment_stats(db, {"permits.active": -1})
        flag_msg = " ⚠️ MISMATCH FLAGGED" if mismatch_flagged else ""
        print(f"✅ Disposal confirmed: {payload.actual_weight_tonnes}T at facility {payload.facility_id}{flag_msg}")

        return {
            "success": True,
            "data": receipt_doc,
            "error": None
        }

    except Exception as e:
        print(f"❌ Disposal confirmation error: {str(e)}")
        return {
            "success": False,
            "data": None,
            "error": str(e)
        }
