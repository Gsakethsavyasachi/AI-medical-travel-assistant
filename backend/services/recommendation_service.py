from typing import Any, Dict, List


def normalize_text(value: Any) -> str:
    """
    Convert a value into normalized lowercase text.
    """

    if value is None:
        return ""

    return str(value).strip().casefold()


def specialty_matches(
    specialties: List[str],
    requested_specialty: str
) -> bool:
    """
    Check whether a hospital contains the requested specialty.

    This function does not invent or modify specialty data.
    """

    if not requested_specialty:
        return True

    requested = normalize_text(requested_specialty)

    for specialty in specialties or []:

        if requested in normalize_text(specialty):
            return True

    return False


def calculate_recommendation_score(
    hospital: Dict[str, Any],
    requested_specialty: str | None = None,
    emergency_required: bool | None = None,
    open_24x7_required: bool | None = None
) -> float:
    """
    Calculate a recommendation score.

    Higher score = better recommendation.

    Ranking factors:
    - Specialty match
    - Emergency availability when requested
    - 24x7 availability when requested
    - Shorter road distance
    - Shorter travel duration
    """

    score = 0.0

    specialties = hospital.get("specialties", [])

    distance_km = hospital.get("distance_km")
    duration_minutes = hospital.get("duration_minutes")

    # ---------------------------------------------------------
    # Specialty match
    # ---------------------------------------------------------

    if requested_specialty:

        if specialty_matches(
            specialties,
            requested_specialty
        ):
            score += 50

    # ---------------------------------------------------------
    # Emergency requirement
    # ---------------------------------------------------------

    if emergency_required is True:

        if hospital.get("emergency_available") is True:
            score += 30
        else:
            score -= 30

    # ---------------------------------------------------------
    # 24x7 requirement
    # ---------------------------------------------------------

    if open_24x7_required is True:

        if hospital.get("open_24x7") is True:
            score += 15
        else:
            score -= 15

    # ---------------------------------------------------------
    # Distance
    # ---------------------------------------------------------

    if isinstance(distance_km, (int, float)):

        score += max(
            0,
            20 - float(distance_km)
        )

    # ---------------------------------------------------------
    # Travel time
    # ---------------------------------------------------------

    if isinstance(duration_minutes, (int, float)):

        score += max(
            0,
            10 - (float(duration_minutes) / 3)
        )

    return round(score, 2)


def build_recommendation_reasons(
    hospital: Dict[str, Any],
    requested_specialty: str | None = None,
    emergency_required: bool | None = None,
    open_24x7_required: bool | None = None
) -> List[str]:
    """
    Explain the factors that contributed to the recommendation.

    This function does not change the recommendation score.
    It only produces human-readable explanations based on
    the hospital's existing data.
    """

    reasons = []

    specialties = hospital.get("specialties", [])

    distance_km = hospital.get("distance_km")
    duration_minutes = hospital.get("duration_minutes")

    # ---------------------------------------------------------
    # Specialty
    # ---------------------------------------------------------

    if requested_specialty:

        if specialty_matches(
            specialties,
            requested_specialty
        ):
            reasons.append(
                f"Matches requested specialty: {requested_specialty}"
            )
        else:
            reasons.append(
                f"Does not match requested specialty: {requested_specialty}"
            )

    # ---------------------------------------------------------
    # Emergency
    # ---------------------------------------------------------

    if emergency_required is True:

        if hospital.get("emergency_available") is True:
            reasons.append(
                "Emergency services are available"
            )
        else:
            reasons.append(
                "Emergency services are not available"
            )

    # ---------------------------------------------------------
    # 24x7
    # ---------------------------------------------------------

    if open_24x7_required is True:

        if hospital.get("open_24x7") is True:
            reasons.append(
                "Hospital is open 24x7"
            )
        else:
            reasons.append(
                "Hospital is not marked as open 24x7"
            )

    # ---------------------------------------------------------
    # Driving distance
    # ---------------------------------------------------------

    if isinstance(distance_km, (int, float)):

        reasons.append(
            f"Driving distance: {float(distance_km):.2f} km"
        )

    # ---------------------------------------------------------
    # Driving time
    # ---------------------------------------------------------

    if isinstance(duration_minutes, (int, float)):

        reasons.append(
            f"Estimated driving time: "
            f"{float(duration_minutes):.1f} minutes"
        )

    # ---------------------------------------------------------
    # Fallback
    # ---------------------------------------------------------

    if not reasons:

        reasons.append(
            "Recommendation based on available hospital data"
        )

    return reasons


def rank_hospitals(
    hospitals: List[Dict[str, Any]],
    requested_specialty: str | None = None,
    emergency_required: bool | None = None,
    open_24x7_required: bool | None = None
) -> List[Dict[str, Any]]:
    """
    Rank hospitals according to the recommendation score.

    Phase 6.3 addition:
    - Adds recommendation reasons.

    Existing scoring and ranking behavior is preserved.
    """

    ranked = []

    for hospital in hospitals:

        hospital_copy = dict(hospital)

        # -----------------------------------------------------
        # Calculate score
        # -----------------------------------------------------

        score = calculate_recommendation_score(
            hospital=hospital_copy,
            requested_specialty=requested_specialty,
            emergency_required=emergency_required,
            open_24x7_required=open_24x7_required
        )

        hospital_copy["recommendation_score"] = score

        # -----------------------------------------------------
        # Build explanation
        # -----------------------------------------------------

        hospital_copy["recommendation_reasons"] = (
            build_recommendation_reasons(
                hospital=hospital_copy,
                requested_specialty=requested_specialty,
                emergency_required=emergency_required,
                open_24x7_required=open_24x7_required
            )
        )

        ranked.append(hospital_copy)

    # ---------------------------------------------------------
    # Sort by:
    #
    # 1. Recommendation score descending
    # 2. Distance ascending
    # 3. Travel time ascending
    # ---------------------------------------------------------

    ranked.sort(
        key=lambda hospital: (
            -hospital.get(
                "recommendation_score",
                0
            ),
            hospital.get(
                "distance_km",
                float("inf")
            ),
            hospital.get(
                "duration_minutes",
                float("inf")
            )
        )
    )

    # ---------------------------------------------------------
    # Add recommendation rank
    # ---------------------------------------------------------

    for index, hospital in enumerate(
        ranked,
        start=1
    ):

        hospital["recommendation_rank"] = index

    return ranked