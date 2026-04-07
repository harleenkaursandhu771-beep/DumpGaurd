"""
Dumps routes — Detection upload, history, and management.

Required Firestore composite indexes:
1) collection: dumps | fields: detected_at DESC, severity ASC
2) collection: dumps | fields: detected_at DESC, status ASC
3) collection: dumps | fields: detected_at DESC, source ASC
4) collection: dumps | fields: detected_at DESC, severity ASC, status ASC
5) collection: dumps | fields: detected_at DESC, severity ASC, source ASC
6) collection: dumps | fields: detected_at DESC, status ASC, source ASC
7) collection: dumps | fields: detected_at DESC, severity ASC, status ASC, source ASC
"""

import uuid
import datetime
from fastapi import APIRouter, UploadFile, File, Query, Depends, Form
from typing import Optional
from pydantic import BaseModel, Field, field_validator
from utils.stats_counter import increment_stats

router = APIRouter()


class DetectDumpRequest(BaseModel):
    lat: float = Field(..., ge=-90, le=90)
    lng: float = Field(..., ge=-180, le=180)
    source: str = Field(default="citizen", min_length=1, max_length=64)

    @classmethod
    def as_form(
        cls,
        lat: float = Form(...),
        lng: float = Form(...),
        source: str = Form("citizen"),
    ):
        return cls(lat=lat, lng=lng, source=source)


@router.post("/detect-dump")
async def detect_dump_endpoint(
    image: UploadFile = File(...),
    payload: DetectDumpRequest = Depends(DetectDumpRequest.as_form),
):
    """Upload an image + GPS coordinates → run AI detection → save to Firestore."""
    try:
        from supabase_config import db
        from ai.detector import detect_dump, save_detection_image

        # Validate file size
        import os
        max_size = int(os.getenv("MAX_IMAGE_SIZE_MB", 10)) * 1024 * 1024
        image_bytes = await image.read()

        if len(image_bytes) > max_size:
            return {
                "success": False,
                "data": None,
                "error": f"Image too large. Maximum size is {max_size // (1024*1024)}MB"
            }

        # Run AI detection
        result = detect_dump(image_bytes, payload.lat, payload.lng)

        dump_id = str(uuid.uuid4())
        image_url = ""

        if result["detected"]:
            image_url = save_detection_image(image_bytes, dump_id)

        # Save to Firestore
        dump_doc = {
            "dump_id": dump_id,
            "image_url": image_url,
            "lat": payload.lat,
            "lng": payload.lng,
            "severity": result["severity"],
            "confidence": result["confidence"],
            "coverage_percent": result["coverage_percent"],
            "detected_at": datetime.datetime.now().isoformat(),
            "source": payload.source,
            "status": "pending" if result["detected"] else "dismissed",
            "contractor_id": "",
            "bounding_boxes": result["bounding_boxes"]
        }

        db.collection("dumps").document(dump_id).set(dump_doc)
        increment_stats(db, {
            "dumps.total": 1,
            "dumps.pending": 1 if dump_doc["status"] == "pending" else 0,
            "dumps.resolved": 0,
            f"dumps.{dump_doc['severity']}": 1,
        })
        print(f"✅ Dump detected & saved: {dump_id} | severity={result['severity']}")

        return {
            "success": True,
            "data": dump_doc,
            "error": None
        }

    except Exception as e:
        print(f"❌ Detect dump error: {str(e)}")
        return {
            "success": False,
            "data": None,
            "error": str(e)
        }


@router.get("/dumps/history")
async def get_dumps_history(
    limit: int = Query(20, ge=1, le=100),
    cursor: Optional[str] = Query(None),
    severity: Optional[str] = Query(None),
    status: Optional[str] = Query(None),
    source: Optional[str] = Query(None),
):
    """Get paginated dump history with optional filters (cursor-based)."""
    try:
        from supabase_config import db

        base_query = db.collection("dumps").order_by(
            "detected_at",
            direction="desc"
        )

        query = base_query
        if severity:
            query = query.where("severity", "==", severity)
        if status:
            query = query.where("status", "==", status)
        if source:
            query = query.where("source", "==", source)

        if cursor:
            cursor_doc = db.collection("dumps").document(cursor).get()
            if cursor_doc.exists:
                query = query.start_after(cursor_doc)

        docs = list(query.limit(limit).stream())
        page_dumps = [doc.to_dict() for doc in docs]
        next_cursor = docs[-1].id if docs else None

        return {
            "success": True,
            "data": {
                "dumps": page_dumps,
                "limit": limit,
                "count": len(page_dumps),
                "next_cursor": next_cursor,
            },
            "error": None
        }

    except Exception as e:
        message = str(e)
        if "index" in message.lower() or "FAILED_PRECONDITION" in message:
            message = (
                "Missing Firestore composite index for selected filters. "
                "Create the indexes listed in routes/dumps.py header."
            )
        print(f"❌ Dumps history error: {str(e)}")
        return {
            "success": False,
            "data": None,
            "error": message
        }


@router.patch("/dumps/{dump_id}/acknowledge")
async def acknowledge_dump(dump_id: str):
    """Mark a dump as resolved (acknowledged)."""
    try:
        from supabase_config import db

        ref = db.collection("dumps").document(dump_id)
        doc = ref.get()
        if not doc.exists:
            return {"success": False, "data": None, "error": "Dump not found"}

        current = doc.to_dict()
        if current.get("status") == "resolved":
            return {"success": True, "data": current, "error": None}

        ref.update({"status": "resolved"})
        increment_stats(db, {"dumps.pending": -1, "dumps.resolved": 1})
        current["status"] = "resolved"
        print(f"✅ Dump acknowledged: {dump_id}")
        return {"success": True, "data": current, "error": None}
    except Exception as e:
        print(f"❌ Acknowledge error: {str(e)}")
        return {"success": False, "data": None, "error": str(e)}
