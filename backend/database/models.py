from sqlalchemy import Column, String, Float, Boolean, Text

from backend.database.database import Base


class Hospital(Base):

    __tablename__ = "hospitals"

    hospital_id = Column(
        String,
        primary_key=True,
        index=True
    )

    hospital_name = Column(
        String,
        nullable=False
    )

    city = Column(
        String,
        nullable=False,
        index=True
    )

    state = Column(
        String,
        nullable=False
    )

    country = Column(
        String,
        nullable=False
    )

    address = Column(
        Text,
        nullable=False
    )

    latitude = Column(
        Float,
        nullable=False
    )

    longitude = Column(
        Float,
        nullable=False
    )

    specialties = Column(
        Text,
        nullable=False
    )

    emergency_available = Column(
        Boolean,
        default=False
    )

    open_24x7 = Column(
        Boolean,
        default=False
    )

    languages = Column(
        Text,
        nullable=False
    )

    phone = Column(
        String
    )

    website = Column(
        String
    )

    verification_status = Column(
        String,
        default="unknown"
    )

    verification_source = Column(
        String
    )

    last_verified = Column(
        String
    )
