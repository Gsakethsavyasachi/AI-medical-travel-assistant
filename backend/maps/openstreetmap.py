import requests


class OpenStreetMapService:

    NOMINATIM_URL = (
        "https://nominatim.openstreetmap.org/search"
    )

    OSRM_URL = (
        "https://router.project-osrm.org"
    )

    HEADERS = {
        "User-Agent": (
            "AI-Medical-Travel-Assistant/1.0"
        )
    }

    # ========================================================
    # GEOCODING
    # ========================================================

    def geocode_address(
        self,
        address: str
    ):

        if not address or not address.strip():

            return {
                "success": False,
                "message": "Address is required."
            }

        params = {
            "q": address,
            "format": "jsonv2",
            "limit": 1,
            "countrycodes": "in"
        }

        response = requests.get(
            self.NOMINATIM_URL,
            params=params,
            headers=self.HEADERS,
            timeout=15
        )

        response.raise_for_status()

        data = response.json()

        if not data:

            return {
                "success": False,
                "message": "Location not found."
            }

        result = data[0]

        return {
            "success": True,
            "formatted_address": result.get(
                "display_name"
            ),
            "latitude": float(
                result["lat"]
            ),
            "longitude": float(
                result["lon"]
            )
        }

    # ========================================================
    # ROUTE CALCULATION
    # ========================================================

    def calculate_route(
        self,
        origin_latitude: float,
        origin_longitude: float,
        destination_latitude: float,
        destination_longitude: float
    ):

        # ----------------------------------------------------
        # Validate coordinates
        # ----------------------------------------------------

        if not -90 <= origin_latitude <= 90:

            return {
                "success": False,
                "message": (
                    "Invalid origin latitude."
                )
            }

        if not -180 <= origin_longitude <= 180:

            return {
                "success": False,
                "message": (
                    "Invalid origin longitude."
                )
            }

        if not -90 <= destination_latitude <= 90:

            return {
                "success": False,
                "message": (
                    "Invalid destination latitude."
                )
            }

        if not -180 <= destination_longitude <= 180:

            return {
                "success": False,
                "message": (
                    "Invalid destination longitude."
                )
            }

        # ----------------------------------------------------
        # OSRM coordinates
        # ----------------------------------------------------

        coordinates = (
            f"{origin_longitude},{origin_latitude};"
            f"{destination_longitude},{destination_latitude}"
        )

        url = (
            f"{self.OSRM_URL}/route/v1/driving/"
            f"{coordinates}"
        )

        params = {
            "overview": "false"
        }

        response = requests.get(
            url,
            params=params,
            timeout=15
        )

        response.raise_for_status()

        data = response.json()

        if data.get("code") != "Ok":

            return {
                "success": False,
                "message": (
                    "Unable to calculate route."
                )
            }

        routes = data.get("routes", [])

        if not routes:

            return {
                "success": False,
                "message": (
                    "No route found."
                )
            }

        route = routes[0]

        distance_meters = route.get(
            "distance",
            0
        )

        duration_seconds = route.get(
            "duration",
            0
        )

        return {
            "success": True,
            "distance_meters": distance_meters,
            "distance_km": round(
                distance_meters / 1000,
                2
            ),
            "duration_seconds": duration_seconds,
            "duration_minutes": round(
                duration_seconds / 60,
                1
            )
        }

    # ========================================================
    # DIRECTIONS URL
    # ========================================================

    def get_directions_url(
        self,
        origin_latitude,
        origin_longitude,
        destination_latitude,
        destination_longitude
    ):

        return (
            "https://www.openstreetmap.org/directions"
            "?engine=fossgis_osrm_car"
            f"&route="
            f"{origin_latitude},{origin_longitude};"
            f"{destination_latitude},{destination_longitude}"
        )