import re
from typing import Optional

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from backend.database.database import get_db
from backend.database.models import Hospital
from backend.maps.openstreetmap import OpenStreetMapService
from backend.api.maps import hospital_to_dict
from backend.services.recommendation_service import rank_hospitals


router = APIRouter(
    prefix="/assistant",
    tags=["Assistant"]
)


# ============================================================
# OpenStreetMap service
# ============================================================

osm_service = OpenStreetMapService()


# ============================================================
# REQUEST PARSER
# ============================================================

def parse_user_request(
    message: str,
    default_limit: int = 5
) -> dict:
    """
    Convert a natural-language medical request into
    structured search parameters.

    Supported fields:
    - specialty
    - emergency
    - open_24x7
    - radius_km
    - limit
    """

    text = message.strip().lower()

    specialty = None
    emergency = None
    open_24x7 = None
    radius_km = None
    limit = default_limit

    # --------------------------------------------------------
    # Specialty detection
    # --------------------------------------------------------

    specialties = [
        "cardiology",
        "neurology",
        "oncology",
        "orthopedics",
        "orthopaedics",
        "dermatology",
        "gastroenterology",
        "nephrology",
        "urology",
        "ent",
        "pediatrics",
        "paediatrics",
        "gynecology",
        "gynaecology",
        "psychiatry",
        "pulmonology",
        "ophthalmology"
    ]

    for item in specialties:

        if item in text:

            specialty = item

            if specialty == "orthopaedics":
                specialty = "orthopedics"

            elif specialty == "paediatrics":
                specialty = "pediatrics"

            elif specialty == "gynaecology":
                specialty = "gynecology"

            break

    # --------------------------------------------------------
    # Emergency detection
    # --------------------------------------------------------

    emergency_keywords = [
        "emergency",
        "urgent",
        "accident",
        "trauma"
    ]

    if any(
        keyword in text
        for keyword in emergency_keywords
    ):
        emergency = True

    # --------------------------------------------------------
    # 24x7 detection
    # --------------------------------------------------------

    open_24x7_keywords = [
        "24x7",
        "24/7",
        "24 x 7",
        "24 hours",
        "open all day",
        "round the clock"
    ]

    if any(
        keyword in text
        for keyword in open_24x7_keywords
    ):
        open_24x7 = True

    # --------------------------------------------------------
    # Radius detection
    #
    # Examples:
    # "within 10 km"
    # "within 15 kilometers"
    # "within 20 kilometres"
    # "10 km away"
    # --------------------------------------------------------

    radius_patterns = [
        r"within\s+(\d+(?:\.\d+)?)\s*(?:km|kilometer|kilometers|kilometre|kilometres)",
        r"within\s+(\d+(?:\.\d+)?)",
        r"(\d+(?:\.\d+)?)\s*(?:km|kilometer|kilometers|kilometre|kilometres)\s+away"
    ]

    for pattern in radius_patterns:

        match = re.search(
            pattern,
            text
        )

        if match:

            radius_km = float(
                match.group(1)
            )

            break

    # --------------------------------------------------------
    # Limit detection
    #
    # Examples:
    # "show 3 hospitals"
    # "top 5 hospitals"
    # "give me 4 options"
    # --------------------------------------------------------

    limit_patterns = [
        r"(?:show|give|find|list|return|top)\s+(\d+)",
        r"(\d+)\s+(?:hospitals|options|results)"
    ]

    for pattern in limit_patterns:

        match = re.search(
            pattern,
            text
        )

        if match:

            limit = int(
                match.group(1)
            )

            break

    # --------------------------------------------------------
    # Safety limits
    # --------------------------------------------------------

    if limit < 1:
        limit = 1

    if limit > 50:
        limit = 50

    if radius_km is not None:

        if radius_km <= 0:
            radius_km = None

        elif radius_km > 100:
            radius_km = 100.0

    return {
        "specialty": specialty,
        "emergency": emergency,
        "open_24x7": open_24x7,
        "radius_km": radius_km,
        "limit": limit
    }


# ============================================================
# ASSISTANT SEARCH
# ============================================================

@router.get("/search")
def assistant_search(
    message: str,
    origin_latitude: float,
    origin_longitude: float,
    limit: int = 5,
    db: Session = Depends(get_db)
):
    """
    Natural-language medical hospital search.

    Examples:

    /assistant/search
        ?message=I need a cardiology hospital near me

    /assistant/search
        ?message=I need a cardiology hospital within 10 km

    /assistant/search
        ?message=Show me 3 cardiology hospitals within 15 km

    /assistant/search
        ?message=I need an emergency cardiology hospital
    """

    # --------------------------------------------------------
    # Validate message
    # --------------------------------------------------------

    if not message or not message.strip():

        return {
            "success": False,
            "message": "Please provide a medical request."
        }

    # --------------------------------------------------------
    # Parse request
    # --------------------------------------------------------

    parsed = parse_user_request(
        message,
        default_limit=limit
    )

    specialty = parsed["specialty"]
    emergency = parsed["emergency"]
    open_24x7 = parsed["open_24x7"]
    radius_km = parsed["radius_km"]
    result_limit = parsed["limit"]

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

        # Hospitals without coordinates cannot be routed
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

            distance_km = float(
                route["distance_km"]
            )

            # ------------------------------------------------
            # Apply requested radius using road distance
            # ------------------------------------------------

            if (
                radius_km is not None
                and distance_km > radius_km
            ):
                continue

            hospital_data = hospital_to_dict(
                hospital
            )

            hospital_data["distance_km"] = (
                distance_km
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
    # Apply final result limit
    # --------------------------------------------------------

    ranked_hospitals = ranked_hospitals[
        :result_limit
    ]

    # --------------------------------------------------------
    # Return response
    # --------------------------------------------------------

    return {
        "success": True,

        "user_message": message,

        "parsed_request": {
            "specialty": specialty,
            "emergency": emergency,
            "open_24x7": open_24x7,
            "radius_km": radius_km,
            "limit": result_limit
        },

        "origin": {
            "latitude": origin_latitude,
            "longitude": origin_longitude
        },

        "count": len(ranked_hospitals),

        "hospitals": ranked_hospitals
    }


# ============================================================
# HEALTH CHECK
# ============================================================

@router.get("/health")
def assistant_health():

    return {
        "success": True,
        "service": "Medical Travel Assistant"
    }