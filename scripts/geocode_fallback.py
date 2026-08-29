import pandas as pd
import requests
import time
import re
from pathlib import Path


INPUT_FILE = "data/processed/hyderabad_hospitals_geocoded.csv"
OUTPUT_FILE = "data/processed/hyderabad_hospitals_geocoded_v2.csv"

USER_AGENT = "AI-Medical-Travel-Assistant/1.0"

HEADERS = {
    "User-Agent": USER_AGENT
}


def clean_text(value):
    """Clean a text value safely."""

    if pd.isna(value):
        return ""

    value = str(value).strip()

    if value.lower() in ["nan", "none", "0", "0.0"]:
        return ""

    # Remove repeated whitespace
    value = re.sub(r"\s+", " ", value)

    # Clean .0 from pincodes
    value = re.sub(r"\.0$", "", value)

    return value


def clean_pincode(value):
    value = clean_text(value)

    if not value:
        return ""

    # Keep only digits
    value = re.sub(r"\D", "", value)

    return value


def geocode(query):

    url = "https://nominatim.openstreetmap.org/search"

    params = {
        "q": query,
        "format": "json",
        "limit": 1,
        "countrycodes": "in"
    }

    try:

        response = requests.get(
            url,
            params=params,
            headers=HEADERS,
            timeout=15
        )

        if response.status_code != 200:
            return None

        results = response.json()

        if not results:
            return None

        result = results[0]

        return {
            "latitude": float(result["lat"]),
            "longitude": float(result["lon"]),
            "display_name": result.get("display_name", "")
        }

    except Exception as e:

        print("Geocoding error:", e)

        return None


def build_queries(row):

    hospital_name = clean_text(row.get("hospital_name"))
    address = clean_text(row.get("address"))
    pincode = clean_pincode(row.get("pincode"))
    city = clean_text(row.get("city")) or "Hyderabad"
    state = clean_text(row.get("state")) or "Telangana"

    queries = []

    # -------------------------------------------------
    # QUERY 1
    # Hospital + complete address
    # -------------------------------------------------

    if hospital_name and address:

        queries.append(
            f"{hospital_name}, "
            f"{address}, "
            f"{city}, "
            f"{state}, "
            f"{pincode}, India"
        )

    # -------------------------------------------------
    # QUERY 2
    # Address + pincode
    # -------------------------------------------------

    if address:

        queries.append(
            f"{address}, "
            f"{city}, "
            f"{state}, "
            f"{pincode}, India"
        )

    # -------------------------------------------------
    # QUERY 3
    # Hospital + city
    # -------------------------------------------------

    if hospital_name:

        queries.append(
            f"{hospital_name}, "
            f"{city}, "
            f"{state}, India"
        )

    # Remove duplicates
    final_queries = []

    for q in queries:

        if q and q not in final_queries:
            final_queries.append(q)

    return final_queries


def main():

    print("=" * 70)
    print("FALLBACK HOSPITAL GEOCODING")
    print("=" * 70)

    input_path = Path(INPUT_FILE)

    if not input_path.exists():

        print("ERROR:")
        print(f"Input file not found: {INPUT_FILE}")
        return

    df = pd.read_csv(
        INPUT_FILE,
        low_memory=False
    )

    print(f"Total records: {len(df)}")

    # Make sure columns exist
    for column in [
        "latitude",
        "longitude",
        "geocoding_status",
        "geocoding_source",
        "geocoding_query",
        "geocoding_display_name"
    ]:

        if column not in df.columns:
            df[column] = None

    failed_indices = df[
        df["geocoding_status"] != "success"
    ].index.tolist()

    print(f"Already successful: {len(df) - len(failed_indices)}")
    print(f"Need fallback: {len(failed_indices)}")

    successful = 0
    failed = 0

    for counter, index in enumerate(
        failed_indices,
        start=1
    ):

        row = df.loc[index]

        hospital_name = clean_text(
            row.get("hospital_name")
        )

        print()
        print("-" * 70)
        print(
            f"[{counter}/{len(failed_indices)}] "
            f"{hospital_name}"
        )

        queries = build_queries(row)

        found = False

        for query_number, query in enumerate(
            queries,
            start=1
        ):

            print(
                f"Query {query_number}: {query}"
            )

            result = geocode(query)

            # Respect Nominatim rate limit
            time.sleep(1.2)

            if result:

                df.at[index, "latitude"] = result["latitude"]

                df.at[index, "longitude"] = result["longitude"]

                df.at[index, "geocoding_status"] = "success"

                df.at[index, "geocoding_source"] = (
                    "OpenStreetMap Nominatim fallback"
                )

                df.at[index, "geocoding_query"] = query

                df.at[index, "geocoding_display_name"] = (
                    result["display_name"]
                )

                print(
                    "FOUND:",
                    result["latitude"],
                    result["longitude"]
                )

                successful += 1
                found = True

                break

            else:

                print("NOT FOUND")

        if not found:

            df.at[index, "geocoding_status"] = "not_found"

            df.at[index, "geocoding_source"] = (
                "OpenStreetMap Nominatim fallback"
            )

            failed += 1

    # Save
    df.to_csv(
        OUTPUT_FILE,
        index=False
    )

    print()
    print("=" * 70)
    print("FALLBACK GEOCODING COMPLETE")
    print("=" * 70)

    print(
        f"Fallback successful: {successful}"
    )

    print(
        f"Still unresolved: {failed}"
    )

    print(
        f"Output: {OUTPUT_FILE}"
    )

    total_success = (
        df["geocoding_status"] == "success"
    ).sum()

    print(
        f"Total coordinates available: "
        f"{total_success}/{len(df)}"
    )

    percentage = (
        total_success / len(df) * 100
    )

    print(
        f"Overall success rate: "
        f"{percentage:.2f}%"
    )


if __name__ == "__main__":
    main()