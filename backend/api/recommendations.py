from typing import Optional

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from backend.database.database import get_db
from backend.database.models import Hospital
from backend.maps.openstreetmap import OpenStreetMapService
from backend.api.maps import hospital_to_dict
from backend.services.recommendation_service import rank_hospitals


router = APIRouter(
    prefix="/recommendations",
    tags=["Recommendations"]
)


# ============================================================
# OpenStreetMap service
# ============================================================

osm_service = OpenStreetMapService()


# ============================================================
# RECOMMEND HOSPITALS
# ============================================================

@router.get("/hospitals")
def recommend_hospitals(
    origin_latitude: float,
    origin_longitude: float,
    specialty: Optional[str] = None,
    emergency: Optional[bool] = None,
    open_24x7: Optional[bool] = None,
    limit: int = 5,
    db: Session = Depends(get_db)
):
    """
    Return hospitals ranked by the recommendation engine.

    The endpoint:

    1. Retrieves hospitals from the database.
    2. Applies specialty filtering when provided.
    3. Applies emergency filtering when provided.
    4. Applies 24x7 filtering when provided.
    5. Calculates actual driving distance/time using OSRM.
    6. Sends the resulting hospitals to the recommendation engine.
    7. Returns ranked hospitals.
    """

    # --------------------------------------------------------
    # Validate limit
    # --------------------------------------------------------

    if limit < 1:
        limit = 1

    if limit > 50:
        limit = 50

    # --------------------------------------------------------
    # Build database query
    # --------------------------------------------------------

    query = db.query(Hospital)

    # --------------------------------------------------------
    # Specialty filter
    # --------------------------------------------------------

    if specialty:
        query = query.filter(
            Hospital.specialties.ilike(
                f"%{specialty}%"
            )
        )

    # --------------------------------------------------------
    # Emergency filter
    # --------------------------------------------------------

    if emergency is not None:
        query = query.filter(
            Hospital.emergency_available == emergency
        )

    # --------------------------------------------------------
    # 24x7 filter
    # --------------------------------------------------------

    if open_24x7 is not None:
        query = query.filter(
            Hospital.open_24x7 == open_24x7
        )

    hospitals = query.all()

    routed_hospitals = []

    # --------------------------------------------------------
    # Calculate actual driving routes
    # --------------------------------------------------------

    for hospital in hospitals:

        # Hospitals must have coordinates
        if (
            hospital.latitude is None
            or hospital.longitude is None
        ):
            continue

        try:

            route = osm_service.calculate_route(
                origin_latitude=origin_latitude,
                origin_longitude=origin_longitude,
                destination_latitude=hospital.latitude,
                destination_longitude=hospital.longitude
            )

            if not route.get("success"):
                continue

            hospital_data = hospital_to_dict(
                hospital
            )

            hospital_data["distance_km"] = (
                route["distance_km"]
            )

            hospital_data["duration_minutes"] = (
                route["duration_minutes"]
            )

            hospital_data["directions_url"] = (
                osm_service.get_directions_url(
                    origin_latitude,
                    origin_longitude,
                    hospital.latitude,
                    hospital.longitude
                )
            )

            routed_hospitals.append(
                hospital_data
            )

        except Exception:
            continue

    # --------------------------------------------------------
    # Rank hospitals
    # --------------------------------------------------------

    ranked_hospitals = rank_hospitals(
        routed_hospitals,
        specialty,
        emergency,
        open_24x7
    )

    # --------------------------------------------------------
    # Apply final limit
    # --------------------------------------------------------

    ranked_hospitals = ranked_hospitals[:limit]

    # --------------------------------------------------------
    # Return response
    # --------------------------------------------------------

    return {
        "success": True,

        "origin": {
            "latitude": origin_latitude,
            "longitude": origin_longitude
        },

        "filters": {
            "specialty": specialty,
            "emergency": emergency,
            "open_24x7": open_24x7,
            "limit": limit
        },

        "count": len(ranked_hospitals),

        "hospitals": ranked_hospitals
    }


# ============================================================
# HEALTH CHECK
# ============================================================

@router.get("/health")
def recommendations_health():
    return {
        "success": True,
        "service": "Hospital Recommendation Service"
    }