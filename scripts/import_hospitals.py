import pandas as pd

from backend.database.database import SessionLocal
from backend.database.models import Hospital


CSV_PATH = "data/processed/hyderabad_hospitals_final.csv"


def clean_text(value):
    """Convert NaN/empty values into a safe string."""
    if pd.isna(value):
        return ""

    value = str(value).strip()

    if value.lower() in ["nan", "none", "null"]:
        return ""

    return value


def clean_bool(value):
    """Convert common CSV boolean values into Python bool."""
    if pd.isna(value):
        return False

    value = str(value).strip().lower()

    return value in [
        "true",
        "1",
        "yes",
        "y",
        "available",
    ]


def import_hospitals():

    print("=" * 70)
    print("IMPORTING REAL HOSPITAL DATA")
    print("=" * 70)

    # ---------------------------------------------------------
    # 1. Read CSV
    # ---------------------------------------------------------

    print("\nReading dataset...")

    df = pd.read_csv(
        CSV_PATH,
        low_memory=False
    )

    print(f"Total records in CSV: {len(df)}")

    # ---------------------------------------------------------
    # 2. Keep only hospitals with coordinates
    # ---------------------------------------------------------

    df = df[
        (df["location_status"] == "location_ready")
        & df["latitude"].notna()
        & df["longitude"].notna()
    ].copy()

    print(f"Location-ready hospitals: {len(df)}")

    # ---------------------------------------------------------
    # 3. Open database
    # ---------------------------------------------------------

    db = SessionLocal()

    try:

        print("\nClearing existing hospital records...")

        db.query(Hospital).delete()

        db.commit()

        print("Existing hospital records deleted.")

        # -----------------------------------------------------
        # 4. Import hospitals
        # -----------------------------------------------------

        imported = 0

        for _, row in df.iterrows():

            hospital = Hospital(

                hospital_id=clean_text(
                    row["hospital_id"]
                ),

                hospital_name=clean_text(
                    row["hospital_name"]
                ) or "Unknown Hospital",

                city=clean_text(
                    row["city"]
                ) or "Hyderabad",

                state=clean_text(
                    row["state"]
                ) or "Telangana",

                country=clean_text(
                    row["country"]
                ) or "India",

                address=clean_text(
                    row["address"]
                ) or "Address unavailable",

                latitude=float(
                    row["latitude"]
                ),

                longitude=float(
                    row["longitude"]
                ),

                specialties=clean_text(
                    row["specialties"]
                ),

                emergency_available=clean_bool(
                    row["emergency_available"]
                ),

                open_24x7=clean_bool(
                    row["open_24x7"]
                ),

                languages=clean_text(
                    row["languages"]
                ),

                phone=clean_text(
                    row["phone"]
                ),

                website=clean_text(
                    row["website"]
                ),

                verification_status=clean_text(
                    row["verification_status"]
                ) or "unknown",

                verification_source=clean_text(
                    row["verification_source"]
                ),

                last_verified=clean_text(
                    row["geocoding_status"]
                )
            )

            db.add(hospital)

            imported += 1

            if imported % 50 == 0:
                print(f"Imported: {imported}")

        # -----------------------------------------------------
        # 5. Commit
        # -----------------------------------------------------

        db.commit()

        print("\n" + "=" * 70)
        print("IMPORT COMPLETE")
        print("=" * 70)

        print(f"Successfully imported: {imported}")

    except Exception as e:

        db.rollback()

        print("\nERROR:")
        print(e)

        raise

    finally:

        db.close()


if __name__ == "__main__":
    import_hospitals()