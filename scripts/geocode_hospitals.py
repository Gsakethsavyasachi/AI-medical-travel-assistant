import pandas as pd
import time
from pathlib import Path
from geopy.geocoders import Nominatim
from geopy.exc import GeocoderTimedOut, GeocoderServiceError


INPUT_FILE = Path("data/processed/hyderabad_hospitals.csv")
OUTPUT_FILE = Path("data/processed/hyderabad_hospitals_geocoded.csv")
FAILED_FILE = Path("data/processed/hyderabad_hospitals_failed.csv")

geolocator = Nominatim(
    user_agent="ai-medical-travel-assistant-student-project"
)


def clean(value):
    if pd.isna(value):
        return ""

    value = str(value).strip()

    if value.lower() in {
        "",
        "nan",
        "none",
        "null",
        "0",
        "na",
        "n/a",
    }:
        return ""

    if value.endswith(".0"):
        try:
            number = float(value)

            if number.is_integer():
                value = str(int(number))
        except ValueError:
            pass

    return value


def build_queries(row):

    hospital_name = clean(row.get("hospital_name"))
    address = clean(row.get("address"))
    pincode = clean(row.get("pincode"))

    queries = []

    if hospital_name:
        queries.append(
            f"{hospital_name}, Hyderabad, Telangana, India"
        )

    if hospital_name and address:
        queries.append(
            f"{hospital_name}, {address}, Hyderabad, Telangana, India"
        )

    if address:
        queries.append(
            f"{address}, Hyderabad, Telangana, India"
        )

    if hospital_name and pincode:
        queries.append(
            f"{hospital_name}, {pincode}, Hyderabad, Telangana, India"
        )

    if address and pincode:
        queries.append(
            f"{address}, {pincode}, Hyderabad, Telangana, India"
        )

    address_lower = address.lower()

    if "moujam jahi" in address_lower or "moazam jahi" in address_lower:
        queries.append(
            "Mouzam Jahi Market, Hyderabad, Telangana, India"
        )

    if "eden gardens" in address_lower or "ramkote" in address_lower:
        queries.append(
            "Ramkoti, Hyderabad, Telangana, India"
        )

    if "saleemnagar" in address_lower:
        queries.append(
            "Saleem Nagar, Hyderabad, Telangana, India"
        )

    if "bogulkunta" in address_lower:
        queries.append(
            "Bogulkunta, Hyderabad, Telangana, India"
        )

    return list(dict.fromkeys(queries))


def geocode_queries(queries):

    for query in queries:

        print(f"    Trying: {query}")

        try:

            location = geolocator.geocode(
                query,
                exactly_one=True,
                country_codes="in",
                timeout=15
            )

            if location:

                return (
                    location.latitude,
                    location.longitude,
                    query
                )

        except (
            GeocoderTimedOut,
            GeocoderServiceError
        ) as error:

            print(f"    Geocoder error: {error}")

        time.sleep(1.2)

    return None, None, None


def main():

    print("=" * 70)
    print("HOSPITAL GEOCODING PIPELINE")
    print("=" * 70)

    # ---------------------------------------------------------
    # Load source dataset
    # ---------------------------------------------------------

    df = pd.read_csv(
        INPUT_FILE,
        low_memory=False
    )

    print(f"\nLoaded hospitals: {len(df)}")

    # ---------------------------------------------------------
    # If previous geocoded file exists, resume from it
    # ---------------------------------------------------------

    if OUTPUT_FILE.exists():

        print("\nExisting geocoding file found.")
        print("Resuming previous progress...")

        existing = pd.read_csv(
            OUTPUT_FILE,
            low_memory=False
        )

        if len(existing) == len(df):

            df = existing

    # ---------------------------------------------------------
    # Required columns
    # ---------------------------------------------------------

    for column in [
        "latitude",
        "longitude",
        "geocoding_status",
        "geocoding_source",
        "geocoding_query"
    ]:

        if column not in df.columns:
            df[column] = ""

    # ---------------------------------------------------------
    # Process hospitals
    # ---------------------------------------------------------

    successful = 0
    failed = 0

    total = len(df)

    for index, row in df.iterrows():

        status = clean(row.get("geocoding_status"))

        # Skip already successful hospitals
        if status == "success":

            successful += 1

            continue

        hospital_name = clean(
            row.get("hospital_name")
        )

        print("\n" + "-" * 70)

        print(
            f"[{index + 1}/{total}] {hospital_name}"
        )

        queries = build_queries(row)

        latitude, longitude, query = geocode_queries(
            queries
        )

        if latitude is not None:

            df.at[index, "latitude"] = latitude
            df.at[index, "longitude"] = longitude

            df.at[index, "geocoding_status"] = "success"

            df.at[index, "geocoding_source"] = "Nominatim"

            df.at[index, "geocoding_query"] = query

            successful += 1

            print(
                f"    FOUND: {latitude}, {longitude}"
            )

        else:

            df.at[index, "geocoding_status"] = "not_found"

            df.at[index, "geocoding_source"] = ""

            failed += 1

            print("    NOT FOUND")

        # -----------------------------------------------------
        # Save after every hospital
        # -----------------------------------------------------

        df.to_csv(
            OUTPUT_FILE,
            index=False,
            encoding="utf-8"
        )

    # ---------------------------------------------------------
    # Save failed hospitals separately
    # ---------------------------------------------------------

    failed_df = df[
        df["geocoding_status"] != "success"
    ].copy()

    failed_df.to_csv(
        FAILED_FILE,
        index=False,
        encoding="utf-8"
    )

    # ---------------------------------------------------------
    # Final report
    # ---------------------------------------------------------

    print("\n")
    print("=" * 70)
    print("GEOCODING COMPLETE")
    print("=" * 70)

    print(f"Total hospitals: {total}")
    print(f"Successfully geocoded: {successful}")
    print(f"Failed: {len(failed_df)}")

    print("\nSuccessful percentage:")

    if total > 0:

        percentage = (
            successful / total
        ) * 100

        print(
            f"{percentage:.2f}%"
        )

    print("\nOutput:")
    print(OUTPUT_FILE)

    print("\nFailed hospitals:")
    print(FAILED_FILE)


if __name__ == "__main__":
    main()