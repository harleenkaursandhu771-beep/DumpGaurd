"""
Citizen routes — Public reporting of illegal C&D waste dumps.
"""

import uuid
import datetime
from fastapi import APIRouter, UploadFile, File, Form, Depends
from pydantic import BaseModel, Field
from utils.stats_counter import increment_stats

router = APIRouter()


class CitizenReportRequest(BaseModel):
    lat: float = Field(..., ge=-90, le=90)
    lng: float = Field(..., ge=-180, le=180)
    description: str = Field(default="", max_length=500)

    @classmethod
    def as_form(
        cls,
        lat: float = Form(...),
        lng: float = Form(...),
        description: str = Form(""),
    ):
        return cls(lat=lat, lng=lng, description=description)


@router.post("/citizen/report")
async def submit_citizen_report(
    image: UploadFile = File(...),
    payload: CitizenReportRequest = Depends(CitizenReportRequest.as_form),
):
    """Public endpoint — no auth required. Citizens can report illegal dumps."""
    try:
        from supabase_config import db, bucket
        from PIL import Image as PILImage
        import io

        report_id = str(uuid.uuid4())
        image_bytes = await image.read()

        # Upload image to Firebase Storage
        blob_path = f"citizen_reports/{report_id}.jpg"
        blob = bucket.blob(blob_path)

        # Convert to JPEG
        img = PILImage.open(io.BytesIO(image_bytes)).convert("RGB")
        output = io.BytesIO()
        img.save(output, format="JPEG", quality=85)
        output.seek(0)

        blob.upload_from_file(output, content_type="image/jpeg")
        blob.make_public()
        image_url = blob.public_url

        report_doc = {
            "report_id": report_id,
            "image_url": image_url,
            "lat": payload.lat,
            "lng": payload.lng,
            "description": payload.description,
            "reported_at": datetime.datetime.now().isoformat(),
            "status": "pending"
        }

        db.collection("citizen_reports").document(report_id).set(report_doc)
        increment_stats(db, {"citizen_reports.total": 1, "citizen_reports.pending": 1})
        print(f"✅ Citizen report received: {report_id}")

        return {
            "success": True,
            "data": report_doc,
            "error": None
        }

    except Exception as e:
        print(f"❌ Citizen report error: {str(e)}")
        return {
            "success": False,
            "data": None,
            "error": str(e)
        }


@router.get("/citizen/reports")
async def list_citizen_reports():
    """Get all citizen reports."""
    try:
        from supabase_config import db

        docs = db.collection("citizen_reports").order_by(
            "reported_at",
            direction="desc"
        ).stream()
        reports = [doc.to_dict() for doc in docs]

        return {
            "success": True,
            "data": reports,
            "error": None
        }

    except Exception as e:
        print(f"❌ List citizen reports error: {str(e)}")
        return {
            "success": False,
            "data": None,
            "error": str(e)
        }
