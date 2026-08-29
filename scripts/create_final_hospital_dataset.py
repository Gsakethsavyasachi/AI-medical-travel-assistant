import pandas as pd
from pathlib import Path

INPUT_FILE = "data/processed/hyderabad_hospitals_geocoded_v2.csv"

OUTPUT_DIR = Path("data/processed")

FINAL_FILE = OUTPUT_DIR / "hyderabad_hospitals_final.csv"
LOCATION_READY_FILE = OUTPUT_DIR / "hyderabad_hospitals_location_ready.csv"
UNRESOLVED_FILE = OUTPUT_DIR / "hyderabad_hospitals_unresolved.csv"


def main():

    print("=" * 70)
    print("CREATING FINAL HOSPITAL DATASET")
    print("=" * 70)

    df = pd.read_csv(
        INPUT_FILE,
        low_memory=False
    )

    print(f"Input hospitals: {len(df)}")

    # --------------------------------------------------
    # Normalize coordinates
    # --------------------------------------------------

    df["latitude"] = pd.to_numeric(
        df["latitude"],
        errors="coerce"
    )

    df["longitude"] = pd.to_numeric(
        df["longitude"],
        errors="coerce"
    )

    # --------------------------------------------------
    # Determine location status
    # --------------------------------------------------

    has_coordinates = (
        df["latitude"].notna()
        &
        df["longitude"].notna()
    )

    df["location_status"] = "unresolved"

    df.loc[
        has_coordinates,
        "location_status"
    ] = "location_ready"

    # --------------------------------------------------
    # Add data provenance
    # --------------------------------------------------

    df["data_source"] = (
        "National Hospital Directory - data.gov.in"
    )

    # --------------------------------------------------
    # Save complete dataset
    # --------------------------------------------------

    df.to_csv(
        FINAL_FILE,
        index=False
    )

    # --------------------------------------------------
    # Save location-ready hospitals
    # --------------------------------------------------

    location_ready = df[
        df["location_status"] == "location_ready"
    ].copy()

    location_ready.to_csv(
        LOCATION_READY_FILE,
        index=False
    )

    # --------------------------------------------------
    # Save unresolved hospitals
    # --------------------------------------------------

    unresolved = df[
        df["location_status"] == "unresolved"
    ].copy()

    unresolved.to_csv(
        UNRESOLVED_FILE,
        index=False
    )

    # --------------------------------------------------
    # Statistics
    # --------------------------------------------------

    print()
    print("FINAL DATASET")
    print("-" * 70)

    print(
        f"Total hospitals:       {len(df)}"
    )

    print(
        f"Location ready:        {len(location_ready)}"
    )

    print(
        f"Unresolved:             {len(unresolved)}"
    )

    percentage = (
        len(location_ready) / len(df) * 100
    )

    print(
        f"Location coverage:     {percentage:.2f}%"
    )

    print()
    print("FILES CREATED")
    print("-" * 70)

    print(FINAL_FILE)
    print(LOCATION_READY_FILE)
    print(UNRESOLVED_FILE)


if __name__ == "__main__":
    main()