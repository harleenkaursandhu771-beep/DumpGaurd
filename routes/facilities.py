"""
Facilities routes — C&D waste processing facility management.
"""

from fastapi import APIRouter, Query
from typing import Optional
from geopy.distance import geodesic

router = APIRouter()


@router.get("/facilities")
async def get_facilities(
    lat: Optional[float] = Query(None),
    lng: Optional[float] = Query(None)
):
    """
    Get all facilities. If lat/lng provided, includes distance and sorts by nearest.
    """
    try:
        from supabase_config import db

        docs = db.collection("facilities").stream()
        facilities = [doc.to_dict() for doc in docs]

        if lat is not None and lng is not None:
            user_location = (lat, lng)
            for facility in facilities:
                f_lat = facility.get("lat", 0)
                f_lng = facility.get("lng", 0)
                if f_lat and f_lng:
                    dist = geodesic(user_location, (f_lat, f_lng)).km
                    facility["distance_km"] = round(dist, 2)
                else:
                    facility["distance_km"] = 9999

            facilities.sort(key=lambda f: f.get("distance_km", 9999))

        return {
            "success": True,
            "data": facilities,
            "error": None
        }

    except Exception as e:
        print(f"❌ Facilities error: {str(e)}")
        return {
            "success": False,
            "data": None,
            "error": str(e)
        }
