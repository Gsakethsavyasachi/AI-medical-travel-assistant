from typing import Optional

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from backend.database.database import get_db
from backend.database.models import Hospital
from backend.maps.openstreetmap import OpenStreetMapService


router = APIRouter(
    prefix="/maps",
    tags=["Maps"]
)


# ============================================================
# OpenStreetMap service
# ============================================================

osm_service = OpenStreetMapService()


# ============================================================
# HOSPITAL → DICTIONARY
# ============================================================

def hospital_to_dict(hospital: Hospital):

    specialties = []

    if hospital.specialties:
        specialties = [
            " ".join(item.split())
            for item in hospital.specialties
            .replace("\n", "|")
            .split("|")
            if item.strip()
        ]

    languages = []

    if hospital.languages:
        languages = [
            " ".join(item.split())
            for item in hospital.languages
            .replace("\n", "|")
            .split("|")
            if item.strip()
        ]

    return {
        "hospital_id": hospital.hospital_id,
        "hospital_name": hospital.hospital_name,
        "city": hospital.city,
        "state": hospital.state,
        "country": hospital.country,
        "address": hospital.address,
        "latitude": hospital.latitude,
        "longitude": hospital.longitude,
        "specialties": specialties,
        "emergency_available": hospital.emergency_available,
        "open_24x7": hospital.open_24x7,
        "languages": languages,
        "phone": hospital.phone,
        "website": hospital.website,
        "verification_status": hospital.verification_status,
        "verification_source": hospital.verification_source,
        "last_verified": hospital.last_verified
    }


# ============================================================
# GEOCODE ADDRESS
# ============================================================

@router.get("/geocode")
def geocode_address(
    address: str
):
    """
    Convert an address into latitude and longitude.

    Example:

    /maps/geocode?address=Care Hospital Banjara Hills Hyderabad
    """

    try:

        result = osm_service.geocode_address(address)

        return result

    except Exception as e:

        return {
            "success": False,
            "message": "Unable to geocode address.",
            "error": str(e)
        }


# ============================================================
# CALCULATE ROUTE
# ============================================================

@router.get("/route")
def get_route(
    origin_latitude: float,
    origin_longitude: float,
    destination_latitude: float,
    destination_longitude: float
):
    """
    Calculate a driving route between two coordinates.

    Uses OSRM.

    Example:

    /maps/route
        ?origin_latitude=17.4917
        &origin_longitude=78.4810
        &destination_latitude=17.412528
        &destination_longitude=78.450403
    """

    try:

        route = osm_service.calculate_route(
            origin_latitude=origin_latitude,
            origin_longitude=origin_longitude,
            destination_latitude=destination_latitude,
            destination_longitude=destination_longitude
        )

        if not route.get("success"):

            return route

        directions_url = osm_service.get_directions_url(
            origin_latitude=origin_latitude,
            origin_longitude=origin_longitude,
            destination_latitude=destination_latitude,
            destination_longitude=destination_longitude
        )

        return {
            "success": True,

            "origin": {
                "latitude": origin_latitude,
                "longitude": origin_longitude
            },

            "destination": {
                "latitude": destination_latitude,
                "longitude": destination_longitude
            },

            "route": {
                "distance_meters": route["distance_meters"],
                "distance_km": route["distance_km"],
                "duration_seconds": route["duration_seconds"],
                "duration_minutes": route["duration_minutes"],
                "directions_url": directions_url
            }
        }

    except Exception as e:

        return {
            "success": False,
            "message": "Unable to calculate route.",
            "error": str(e)
        }


# ============================================================
# NEARBY HOSPITALS + DRIVING ROUTE
# ============================================================

@router.get("/nearby-hospitals")
def get_nearby_hospitals(
    origin_latitude: float,
    origin_longitude: float,
    specialty: Optional[str] = None,
    emergency: Optional[bool] = None,
    limit: int = 10,
    db: Session = Depends(get_db)
):
    """
    Find nearby hospitals and calculate driving routes.

    This endpoint:

    1. Filters hospitals
    2. Removes hospitals without coordinates
    3. Calculates driving route using OSRM
    4. Adds driving distance and travel time
    5. Sorts hospitals by driving distance
    6. Returns only the requested number of hospitals
    """

    # --------------------------------------------------------
    # Validate limit
    # --------------------------------------------------------

    if limit < 1:
        limit = 1

    if limit > 50:
        limit = 50

    # --------------------------------------------------------
    # Build hospital query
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

    hospitals = query.all()

    results = []

    # --------------------------------------------------------
    # Calculate actual driving routes
    # --------------------------------------------------------

    for hospital in hospitals:

        # Skip hospitals without coordinates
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

            hospital_data["distance_km"] = route[
                "distance_km"
            ]

            hospital_data["duration_minutes"] = route[
                "duration_minutes"
            ]

            hospital_data["directions_url"] = (
                osm_service.get_directions_url(
                    origin_latitude,
                    origin_longitude,
                    hospital.latitude,
                    hospital.longitude
                )
            )

            results.append(
                hospital_data
            )

        except Exception:
            continue

    # --------------------------------------------------------
    # Sort by actual driving distance
    # --------------------------------------------------------

    results.sort(
        key=lambda x: x["distance_km"]
    )

    # --------------------------------------------------------
    # Apply limit AFTER sorting
    # --------------------------------------------------------

    results = results[:limit]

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
            "emergency": emergency
        },

        "hospitals": results
    }


# ============================================================
# SIMPLE MAP HEALTH CHECK
# ============================================================

@router.get("/health")
def maps_health():

    return {
        "success": True,
        "service": "OpenStreetMap + OSRM",
        "geocoding": "Nominatim",
        "routing": "OSRM"
    }