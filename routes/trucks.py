"""
Truck tracking routes.
"""

import base64
import datetime
import io
import json
import re
import uuid
from typing import Optional, List

import requests
from fastapi import APIRouter, UploadFile, File, Form, Query, Depends
from pydantic import BaseModel, Field, field_validator
from PIL import Image

from utils.stats_counter import increment_stats

router = APIRouter()


class TruckDetectRequest(BaseModel):
    lat: float = Field(..., ge=-90, le=90)
    lng: float = Field(..., ge=-180, le=180)
    timestamp: str = Field(..., min_length=10)
    camera_id: str = Field(..., min_length=1, max_length=120)

    @classmethod
    def as_form(
        cls,
        lat: float = Form(...),
        lng: float = Form(...),
        timestamp: str = Form(...),
        camera_id: str = Form(...),
    ):
        return cls(lat=lat, lng=lng, timestamp=timestamp, camera_id=camera_id)


class RegisterTruckRequest(BaseModel):
    plate: str = Field(..., min_length=3, max_length=30)
    contractor_id: str = Field(..., min_length=1)
    vehicle_type: str = Field(..., min_length=3, max_length=60)
    permit_ids: List[str] = Field(default_factory=list)

    @field_validator("permit_ids")
    @classmethod
    def validate_permits(cls, value: List[str]):
        return [v for v in value if str(v).strip()]


def _parse_json(content: str):
    cleaned = content.strip()
    cleaned = re.sub(r"^```(?:json)?\s*", "", cleaned, flags=re.IGNORECASE)
    cleaned = re.sub(r"\s*```$", "", cleaned)
    try:
        return json.loads(cleaned)
    except Exception:
        match = re.search(r"\{[\s\S]*\}", cleaned)
        if match:
            try:
                return json.loads(match.group(0))
            except Exception:
                return {}
    return {}


def _upload_image(bucket, image_bytes: bytes, sighting_id: str) -> str:
    image = Image.open(io.BytesIO(image_bytes)).convert("RGB")
    output = io.BytesIO()
    image.save(output, format="JPEG", quality=90)
    output.seek(0)

    blob_path = f"trucks/{sighting_id}.jpg"
    blob = bucket.blob(blob_path)
    blob.upload_from_file(output, content_type="image/jpeg")
    blob.make_public()
    return blob.public_url


@router.post("/truck/detect")
async def detect_truck(
    image: UploadFile = File(...),
    payload: TruckDetectRequest = Depends(TruckDetectRequest.as_form),
):
    try:
        from supabase_config import db, bucket
        import os

        api_key = os.getenv("NVIDIA_TRUCK_KEY", "")
        if not api_key:
            return {"success": False, "data": None, "error": "NVIDIA_TRUCK_KEY missing"}

        image_bytes = await image.read()
        normalized = Image.open(io.BytesIO(image_bytes)).convert("RGB")
        out = io.BytesIO()
        normalized.save(out, format="JPEG", quality=90)
        b64_image = base64.b64encode(out.getvalue()).decode("utf-8")

        prompt = (
            "Analyze this image for construction/demolition trucks or waste transport vehicles. "
            "Respond in JSON only with no markdown, no backticks: "
            "{detected: bool, vehicle_count: int, vehicle_types: [dump_truck/tipper/concrete_mixer/excavator/unknown], "
            "license_plates: [strings], confidence: float 0-1, suspicious: bool, reasoning: string}"
        )

        response = requests.post(
            "https://integrate.api.nvidia.com/v1/chat/completions",
            headers={"Authorization": f"Bearer {api_key}", "Content-Type": "application/json"},
            json={
                "model": "nvidia/nemotron-nano-12b-v2-vl",
                "messages": [
                    {"role": "system", "content": "/no_think"},
                    {
                        "role": "user",
                        "content": [
                            {"type": "text", "text": prompt},
                            {"type": "image_url", "image_url": {"url": f"data:image/jpeg;base64,{b64_image}"}},
                        ],
                    },
                ],
                "temperature": 0.0,
            },
            timeout=60,
        )
        response.raise_for_status()
        parsed = _parse_json(response.json()["choices"][0]["message"]["content"])

        sighting_id = str(uuid.uuid4())
        image_url = _upload_image(bucket, image_bytes, sighting_id)
        now = datetime.datetime.utcnow().isoformat()

        sighting = {
            "sighting_id": sighting_id,
            "camera_id": payload.camera_id,
            "lat": payload.lat,
            "lng": payload.lng,
            "timestamp": payload.timestamp,
            "detected": bool(parsed.get("detected", False)),
            "vehicle_count": int(parsed.get("vehicle_count", 0) or 0),
            "vehicle_types": parsed.get("vehicle_types", []) if isinstance(parsed.get("vehicle_types", []), list) else [],
            "license_plates": parsed.get("license_plates", []) if isinstance(parsed.get("license_plates", []), list) else [],
            "confidence": float(parsed.get("confidence", 0.0) or 0.0),
            "suspicious": bool(parsed.get("suspicious", False)),
            "reasoning": str(parsed.get("reasoning", "")),
            "image_url": image_url,
            "created_at": now,
        }

        db.collection("truck_sightings").document(sighting_id).set(sighting)
        increment_stats(db, {"truck_sightings.total": 1})

        if sighting["suspicious"]:
            alert_id = str(uuid.uuid4())
            alert_doc = {
                "alert_id": alert_id,
                "type": "suspicious_truck",
                "ref_id": sighting_id,
                "lat": payload.lat,
                "lng": payload.lng,
                "severity": "high",
                "message": f"Suspicious truck detected at {payload.camera_id}",
                "created_at": now,
                "resolved": False,
            }
            db.collection("alerts").document(alert_id).set(alert_doc)
            increment_stats(db, {"alerts.unresolved": 1})

        return {"success": True, "data": sighting, "error": None}
    except Exception as e:
        return {"success": False, "data": None, "error": str(e)}


@router.get("/trucks/sightings")
async def get_truck_sightings(
    limit: int = Query(20, ge=1, le=100),
    cursor: Optional[str] = Query(None),
    camera_id: Optional[str] = Query(None),
    suspicious_only: bool = Query(False),
    start_date: Optional[str] = Query(None),
    end_date: Optional[str] = Query(None),
):
    try:
        from supabase_config import db

        query = db.collection("truck_sightings").order_by("created_at", direction="desc")
        if camera_id:
            query = query.where("camera_id", "==", camera_id)
        if suspicious_only:
            query = query.where("suspicious", "==", True)
        if start_date:
            query = query.where("created_at", ">=", start_date)
        if end_date:
            query = query.where("created_at", "<=", end_date)

        if cursor:
            cursor_doc = db.collection("truck_sightings").document(cursor).get()
            if cursor_doc.exists:
                query = query.start_after(cursor_doc)

        docs = list(query.limit(limit).stream())
        sightings = [d.to_dict() for d in docs]
        next_cursor = docs[-1].id if docs else None

        return {"success": True, "data": {"sightings": sightings, "next_cursor": next_cursor, "count": len(sightings)}, "error": None}
    except Exception as e:
        return {"success": False, "data": None, "error": str(e)}


@router.get("/trucks/heatmap")
async def trucks_heatmap():
    try:
        from supabase_config import db
        docs = db.collection("truck_sightings").stream()
        features = []
        for doc in docs:
            s = doc.to_dict()
            features.append({
                "type": "Feature",
                "geometry": {"type": "Point", "coordinates": [s.get("lng", 0), s.get("lat", 0)]},
                "properties": {
                    "sighting_id": s.get("sighting_id"),
                    "vehicle_count": s.get("vehicle_count", 0),
                    "suspicious": s.get("suspicious", False),
                    "camera_id": s.get("camera_id", ""),
                    "timestamp": s.get("timestamp", ""),
                },
            })
        return {"success": True, "data": {"type": "FeatureCollection", "features": features}, "error": None}
    except Exception as e:
        return {"success": False, "data": None, "error": str(e)}


@router.post("/truck/register")
async def register_truck(payload: RegisterTruckRequest):
    try:
        from supabase_config import db
        contractor = db.collection("contractors").document(payload.contractor_id).get()
        if not contractor.exists:
            return {"success": False, "data": None, "error": "contractor_id not found"}

        truck_id = str(uuid.uuid4())
        doc = {
            "truck_id": truck_id,
            "plate": payload.plate.upper().strip(),
            "contractor_id": payload.contractor_id,
            "vehicle_type": payload.vehicle_type,
            "permit_ids": payload.permit_ids,
            "registered_at": datetime.datetime.utcnow().isoformat(),
        }
        db.collection("registered_trucks").document(truck_id).set(doc)
        return {"success": True, "data": doc, "error": None}
    except Exception as e:
        return {"success": False, "data": None, "error": str(e)}


@router.get("/trucks/unregistered")
async def get_unregistered_sightings():
    try:
        from supabase_config import db
        registered_docs = db.collection("registered_trucks").stream()
        registered = set()
        for d in registered_docs:
            plate = (d.to_dict().get("plate") or "").upper().strip()
            if plate:
                registered.add(plate)

        sightings = []
        for d in db.collection("truck_sightings").stream():
            s = d.to_dict()
            plates = [(p or "").upper().strip() for p in s.get("license_plates", [])]
            if plates and all(p not in registered for p in plates):
                sightings.append(s)

        return {"success": True, "data": sightings, "error": None}
    except Exception as e:
        return {"success": False, "data": None, "error": str(e)}

