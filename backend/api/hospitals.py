from typing import Optional
from math import radians, sin, cos, sqrt, atan2

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from backend.database.database import get_db
from backend.database.models import Hospital


router = APIRouter(
    prefix="/hospitals",
    tags=["Hospitals"]
)


# ============================================================
# DISTANCE CALCULATION
# ============================================================

def calculate_distance_km(
    latitude1: float,
    longitude1: float,
    latitude2: float,
    longitude2: float
) -> float:

    earth_radius_km = 6371.0

    lat1 = radians(latitude1)
    lon1 = radians(longitude1)

    lat2 = radians(latitude2)
    lon2 = radians(longitude2)

    dlat = lat2 - lat1
    dlon = lon2 - lon1

    a = (
        sin(dlat / 2) ** 2
        + cos(lat1)
        * cos(lat2)
        * sin(dlon / 2) ** 2
    )

    c = 2 * atan2(
        sqrt(a),
        sqrt(1 - a)
    )

    return earth_radius_km * c


# ============================================================
# TEXT LIST CLEANING
# ============================================================

def clean_pipe_list(value):

    if not value:
        return []

    # Handle both real newline and literal "\n"
    value = (
        str(value)
        .replace("\\n", "|")
        .replace("\r", "|")
        .replace("\n", "|")
    )

    items = []

    for item in value.split("|"):

        item = item.strip()

        if not item:
            continue

        # Remove repeated whitespace
        item = " ".join(item.split())

        if item:
            items.append(item)

    return items


# ============================================================
# CONVERT HOSPITAL TO API RESPONSE
# ============================================================

def hospital_to_dict(hospital: Hospital):

    specialties = clean_pipe_list(
        hospital.specialties
    )

    languages = clean_pipe_list(
        hospital.languages
    )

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
# GET ALL HOSPITALS
# ============================================================

@router.get("/")
def get_hospitals(
    city: Optional[str] = None,
    specialty: Optional[str] = None,
    emergency: Optional[bool] = None,
    db: Session = Depends(get_db)
):

    query = db.query(Hospital)

    # City filter
    if city:

        query = query.filter(
            Hospital.city.ilike(
                f"%{city}%"
            )
        )

    # Specialty filter
    if specialty:

        query = query.filter(
            Hospital.specialties.ilike(
                f"%{specialty}%"
            )
        )

    # Emergency filter
    if emergency is not None:

        query = query.filter(
            Hospital.emergency_available == emergency
        )

    hospitals = query.all()

    results = [
        hospital_to_dict(hospital)
        for hospital in hospitals
    ]

    return {
        "count": len(results),
        "hospitals": results
    }


# ============================================================
# GET SINGLE HOSPITAL
# ============================================================

@router.get("/{hospital_id}")
def get_hospital(
    hospital_id: str,
    db: Session = Depends(get_db)
):

    hospital = (
        db.query(Hospital)
        .filter(
            Hospital.hospital_id == hospital_id
        )
        .first()
    )

    if not hospital:

        raise HTTPException(
            status_code=404,
            detail="Hospital not found"
        )

    return hospital_to_dict(hospital)


# ============================================================
# NEARBY HOSPITAL SEARCH
# ============================================================

@router.get("/nearby/search")
def get_nearby_hospitals(
    origin_latitude: float,
    origin_longitude: float,
    specialty: Optional[str] = None,
    emergency: Optional[bool] = None,
    radius_km: float = 25.0,
    limit: int = 10,
    db: Session = Depends(get_db)
):

    # --------------------------------------------------------
    # VALIDATE ORIGIN
    # --------------------------------------------------------

    if not -90 <= origin_latitude <= 90:

        raise HTTPException(
            status_code=400,
            detail="Invalid latitude. Must be between -90 and 90."
        )

    if not -180 <= origin_longitude <= 180:

        raise HTTPException(
            status_code=400,
            detail="Invalid longitude. Must be between -180 and 180."
        )

    # --------------------------------------------------------
    # VALIDATE RADIUS
    # --------------------------------------------------------

    if radius_km <= 0:

        raise HTTPException(
            status_code=400,
            detail="radius_km must be greater than 0."
        )

    if radius_km > 500:

        raise HTTPException(
            status_code=400,
            detail="radius_km cannot exceed 500 km."
        )

    # --------------------------------------------------------
    # VALIDATE LIMIT
    # --------------------------------------------------------

    if limit <= 0:

        raise HTTPException(
            status_code=400,
            detail="limit must be greater than 0."
        )

    if limit > 100:

        raise HTTPException(
            status_code=400,
            detail="limit cannot exceed 100."
        )

    # --------------------------------------------------------
    # DATABASE QUERY
    # --------------------------------------------------------

    query = db.query(Hospital)

    # Specialty filter
    if specialty:

        query = query.filter(
            Hospital.specialties.ilike(
                f"%{specialty}%"
            )
        )

    # Emergency filter
    if emergency is not None:

        query = query.filter(
            Hospital.emergency_available == emergency
        )

    hospitals = query.all()

    results = []

    # --------------------------------------------------------
    # CALCULATE DISTANCE
    # --------------------------------------------------------

    for hospital in hospitals:

        # Ignore hospitals without coordinates
        if (
            hospital.latitude is None
            or hospital.longitude is None
        ):
            continue

        distance = calculate_distance_km(
            origin_latitude,
            origin_longitude,
            hospital.latitude,
            hospital.longitude
        )

        # Radius filter
        if distance > radius_km:
            continue

        hospital_data = hospital_to_dict(
            hospital
        )

        hospital_data["distance_km"] = round(
            distance,
            2
        )

        results.append(
            hospital_data
        )

    # --------------------------------------------------------
    # SORT NEAREST → FARTHEST
    # --------------------------------------------------------

    results.sort(
        key=lambda x: x["distance_km"]
    )

    # --------------------------------------------------------
    # APPLY LIMIT
    # --------------------------------------------------------

    results = results[:limit]

    # --------------------------------------------------------
    # RETURN RESPONSE
    # --------------------------------------------------------

    return {
        "origin": {
            "latitude": origin_latitude,
            "longitude": origin_longitude
        },
        "filters": {
            "specialty": specialty,
            "emergency": emergency,
            "radius_km": radius_km,
            "limit": limit
        },
        "count": len(results),
        "hospitals": results
    }