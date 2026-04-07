"""
Violations routes — Notice generation, penalty management.
"""

import uuid
import datetime
import os
from fastapi import APIRouter, Form, Depends
from pydantic import BaseModel, Field
from utils.stats_counter import increment_stats

router = APIRouter()


class ViolationNoticeRequest(BaseModel):
    contractor_id: str = Field(..., min_length=1)
    dump_id: str = Field(default="")
    permit_id: str = Field(default="")
    violation_type: str = Field(default="illegal_dumping", min_length=3, max_length=80)
    severity: str = Field(default="moderate")

    @classmethod
    def as_form(
        cls,
        contractor_id: str = Form(...),
        dump_id: str = Form(""),
        permit_id: str = Form(""),
        violation_type: str = Form("illegal_dumping"),
        severity: str = Form("moderate"),
    ):
        return cls(
            contractor_id=contractor_id,
            dump_id=dump_id,
            permit_id=permit_id,
            violation_type=violation_type,
            severity=severity,
        )


@router.post("/violation/notice")
async def create_violation_notice(
    payload: ViolationNoticeRequest = Depends(ViolationNoticeRequest.as_form),
):
    """Generate a violation notice PDF, save to Storage + Firestore."""
    try:
        from supabase_config import db, bucket
        from utils.pdf_generator import generate_violation_notice

        violation_id = str(uuid.uuid4())

        # Determine penalty amount from env
        penalty_map = {
            "minor": int(os.getenv("PENALTY_MINOR", 5000)),
            "moderate": int(os.getenv("PENALTY_MODERATE", 15000)),
            "severe": int(os.getenv("PENALTY_SEVERE", 50000))
        }
        penalty_amount = penalty_map.get(payload.severity, 15000)

        # Get contractor info
        contractor_ref = db.collection("contractors").document(payload.contractor_id)
        contractor = contractor_ref.get()
        contractor_data = contractor.to_dict() if contractor.exists else {
            "name": "Unknown",
            "company": "Unknown",
            "phone": "N/A",
            "email": "N/A"
        }

        # Get dump info if available
        dump_data = None
        if payload.dump_id:
            dump_ref = db.collection("dumps").document(payload.dump_id)
            dump = dump_ref.get()
            if dump.exists:
                dump_data = dump.to_dict()

        violation_data = {
            "violation_id": violation_id,
            "contractor_id": payload.contractor_id,
            "dump_id": payload.dump_id,
            "permit_id": payload.permit_id,
            "violation_type": payload.violation_type,
            "penalty_amount": penalty_amount,
            "status": "issued",
            "issued_at": datetime.datetime.now().isoformat()
        }

        # Generate PDF
        pdf_bytes = generate_violation_notice(violation_data, contractor_data, dump_data)

        # Upload PDF to Firebase Storage
        blob_path = f"notices/{violation_id}.pdf"
        blob = bucket.blob(blob_path)
        blob.upload_from_string(pdf_bytes, content_type="application/pdf")
        blob.make_public()
        pdf_url = blob.public_url

        violation_data["notice_pdf_url"] = pdf_url

        # Save to Firestore
        db.collection("violations").document(violation_id).set(violation_data)
        increment_stats(db, {"violations.total": 1, "violations.total_penalties": penalty_amount})

        # Update contractor violations count
        if contractor.exists:
            current_violations = contractor_data.get("violations_count", 0)
            new_rating = max(1.0, contractor_data.get("rating", 5.0) - 0.5)
            contractor_ref.update({
                "violations_count": current_violations + 1,
                "rating": new_rating
            })

        print(f"📄 Violation notice generated: {violation_id} | ₹{penalty_amount:,}")

        return {
            "success": True,
            "data": violation_data,
            "error": None
        }

    except Exception as e:
        print(f"❌ Violation notice error: {str(e)}")
        return {
            "success": False,
            "data": None,
            "error": str(e)
        }


@router.get("/violations")
async def list_violations():
    """Get all violations."""
    try:
        from supabase_config import db

        docs = db.collection("violations").order_by(
            "issued_at",
            direction="desc"
        ).stream()
        violations = []
        for doc in docs:
            v = doc.to_dict()
            # If location is missing but merged in violation_type as [Location] Desc
            if not v.get("location") and v.get("violation_type", "").startswith("["):
                try:
                    import re
                    match = re.match(r"\[(.*?)\] (.*)", v.get("violation_type", ""))
                    if match:
                        v["location"] = match.group(1)
                        v["violation_type"] = match.group(2)
                except Exception:
                    pass
            violations.append(v)

        return {
            "success": True,
            "data": violations,
            "error": None
        }

    except Exception as e:
        print(f"❌ List violations error: {str(e)}")
        return {
            "success": False,
            "data": None,
            "error": str(e)
        }
