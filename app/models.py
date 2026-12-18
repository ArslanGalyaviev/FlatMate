from sqlalchemy import Boolean, Column, ForeignKey, Integer, String, Text
from sqlalchemy import DateTime, func
from app.database import Base
from sqlalchemy import Date


class User(Base):
    __tablename__ = "users"

    id = Column(Integer, primary_key=True)
    username = Column(String(50), nullable=False)
    email = Column(String(255), unique=True, nullable=False)
    password_hash = Column(Text, nullable=False)
    role = Column(String(20), nullable=False, default="tenant")

    phone = Column(String(20))
    full_name = Column(String(150))
    passport_series = Column(String(4))
    passport_number = Column(String(6))
    passport_issued_by = Column(String(255))
    passport_issue_date = Column(Date)


class Flat(Base):
    __tablename__ = "flats"

    id = Column(Integer, primary_key=True)
    owner_id = Column(Integer, ForeignKey("users.id"), nullable=False)

    title = Column(String(150), nullable=False)
    description = Column(Text)
    city = Column(String(100), nullable=False)
    address = Column(String(255), nullable=False)
    price = Column(Integer, nullable=False)
    square = Column(Integer, nullable=False)
    rooms = Column(Integer, nullable=False)
    floor = Column(Integer)
    total_floors = Column(Integer)

    shared_rent = Column(Boolean, nullable=False, default=False)
    status = Column(String(20), nullable=False, default="draft")
    rejection_reason = Column(Text)


class FlatPhoto(Base):
    __tablename__ = "flat_photos"

    id = Column(Integer, primary_key=True)
    flat_id = Column(
        Integer, ForeignKey("flats.id", ondelete="CASCADE"), nullable=False
    )
    file_key = Column(String(255), nullable=False)


class Document(Base):
    __tablename__ = "documents"

    id = Column(Integer, primary_key=True)
    flat_id = Column(
        Integer, ForeignKey("flats.id", ondelete="CASCADE"), nullable=False
    )
    document_type = Column(String(50), nullable=False)
    file_key = Column(String(255), nullable=False)


class TenantProfile(Base):
    __tablename__ = "tenant_profiles"

    id = Column(Integer, primary_key=True)
    user_id = Column(
        Integer, ForeignKey("users.id", ondelete="CASCADE"), unique=True, nullable=False
    )

    sleep_schedule = Column(String(20), nullable=False)
    smoking = Column(Boolean, nullable=False)
    pets = Column(Boolean, nullable=False)
    cleanliness = Column(Integer, nullable=False)
    guests = Column(String(20), nullable=False)
    noise = Column(String(20), nullable=False)


class FlatProfile(Base):
    __tablename__ = "flat_profiles"

    id = Column(Integer, primary_key=True)
    flat_id = Column(
        Integer, ForeignKey("flats.id", ondelete="CASCADE"), unique=True, nullable=False
    )

    sleep_schedule = Column(String(20), nullable=False)
    smoking = Column(Boolean, nullable=False)
    pets = Column(Boolean, nullable=False)
    cleanliness = Column(Integer, nullable=False)
    guests = Column(String(20), nullable=False)
    noise = Column(String(20), nullable=False)


class Application(Base):
    __tablename__ = "applications"

    id = Column(Integer, primary_key=True)

    flat_id = Column(
        Integer, ForeignKey("flats.id", ondelete="CASCADE"), nullable=False
    )

    tenant_id = Column(
        Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False
    )

    message = Column(Text)
    status = Column(String(20), nullable=False, default="pending")
    created_at = Column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )
