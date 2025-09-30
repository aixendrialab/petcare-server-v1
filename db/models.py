from sqlalchemy.orm import Mapped, mapped_column, declarative_base
from sqlalchemy import String, Integer, ForeignKey, Boolean, Date, UniqueConstraint
Base = declarative_base()
class User(Base):
    __tablename__ = "users"
    id: Mapped[int] = mapped_column(primary_key=True)
    phone: Mapped[str] = mapped_column(String, unique=True, nullable=False)
    email: Mapped[str | None] = mapped_column(String, unique=True)
    name: Mapped[str | None] = mapped_column(String)
    active_role: Mapped[str | None] = mapped_column(String)
class UserRole(Base):
    __tablename__ = "user_roles"
    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"))
    role: Mapped[str] = mapped_column(String, nullable=False)
    __table_args__ = (UniqueConstraint("user_id","role",name="ux_user_roles_user_role"),)
class Pet(Base):
    __tablename__ = "pets"
    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"))
    name: Mapped[str] = mapped_column(String, nullable=False)
    breed: Mapped[str | None] = mapped_column(String)
    dob: Mapped[Date | None] = mapped_column(Date)
    gender: Mapped[str | None] = mapped_column(String)
    vaccine_status: Mapped[str | None] = mapped_column(String)
    rewards: Mapped[str | None] = mapped_column(String)
    picture_uri: Mapped[str | None] = mapped_column(String)
class VetProfile(Base):
    __tablename__ = "vet_profiles"
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), primary_key=True)
    legal_name: Mapped[str | None] = mapped_column(String)
    display_name: Mapped[str | None] = mapped_column(String)
    business_email: Mapped[str | None] = mapped_column(String)
    billing_email: Mapped[str | None] = mapped_column(String)
    billing_address: Mapped[str | None] = mapped_column(String)
    gstin: Mapped[str | None] = mapped_column(String)
    pan: Mapped[str | None] = mapped_column(String)
    qualifications: Mapped[str | None] = mapped_column(String)
    license_no: Mapped[str | None] = mapped_column(String)
    experience_years: Mapped[int | None] = mapped_column(Integer, default=0)
    specialties: Mapped[str | None] = mapped_column(String)
    visit_in_clinic: Mapped[bool] = mapped_column(Boolean, default=True)
    visit_video: Mapped[bool] = mapped_column(Boolean, default=True)
    fee_in_clinic: Mapped[int | None] = mapped_column(Integer, default=0)
    fee_video: Mapped[int | None] = mapped_column(Integer, default=0)
    slot_minutes: Mapped[int] = mapped_column(Integer, default=15)
class VetLocation(Base):
    __tablename__ = "vet_locations"
    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"))
    name: Mapped[str | None] = mapped_column(String)
    line1: Mapped[str | None] = mapped_column(String)
    line2: Mapped[str | None] = mapped_column(String)
    city: Mapped[str | None] = mapped_column(String)
    lat: Mapped[float | None] = mapped_column()
    lng: Mapped[float | None] = mapped_column()
    hours: Mapped[str | None] = mapped_column(String)
    is_primary: Mapped[bool] = mapped_column(Boolean, default=False)
