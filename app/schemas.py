from typing import Literal
from datetime import datetime
from pydantic import BaseModel, ConfigDict, EmailStr, Field
from datetime import date


class UserRegister(BaseModel):
    username: str = Field(min_length=2, max_length=50)
    email: EmailStr
    password: str = Field(min_length=8, max_length=128)
    role: Literal["tenant", "owner"] = "tenant"


class UserLogin(BaseModel):
    email: EmailStr
    password: str


class UserResponse(BaseModel):
    id: int
    username: str
    email: EmailStr
    role: str

    model_config = ConfigDict(from_attributes=True)


class Token(BaseModel):
    access_token: str
    token_type: str = "bearer"


class FlatCreate(BaseModel):
    title: str = Field(min_length=3, max_length=150)
    description: str | None = None
    city: str = Field(min_length=1, max_length=100)
    address: str = Field(min_length=1, max_length=255)
    price: int = Field(gt=0)
    square: int = Field(gt=0)
    rooms: int = Field(ge=0)
    floor: int | None = Field(default=None, gt=0)
    total_floors: int | None = Field(default=None, gt=0)
    shared_rent: bool = False


class FlatResponse(FlatCreate):
    id: int
    owner_id: int
    status: str

    model_config = ConfigDict(from_attributes=True)


class OwnerFlatResponse(FlatResponse):
    rejection_reason: str | None = None


class ProfileData(BaseModel):
    sleep_schedule: Literal["early", "late", "mixed"]
    smoking: bool
    pets: bool
    cleanliness: int = Field(ge=1, le=5)
    guests: Literal["rarely", "sometimes", "often"]
    noise: Literal["quiet", "moderate", "loud"]

    model_config = ConfigDict(from_attributes=True)


class MatchingResponse(BaseModel):
    score: int
    mismatches: list[str]


class ApplicationCreate(BaseModel):
    message: str | None = Field(default=None, max_length=1000)


class ApplicationResponse(BaseModel):
    id: int
    flat_id: int
    tenant_id: int
    message: str | None
    status: str
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)


class ReceivedApplicationResponse(ApplicationResponse):
    tenant_name: str


class PersonalData(BaseModel):
    full_name: str = Field(min_length=3, max_length=150)
    phone: str = Field(min_length=10, max_length=20)
    passport_series: str = Field(pattern=r"^[0-9]{4}$")
    passport_number: str = Field(pattern=r"^[0-9]{6}$")
    passport_issued_by: str = Field(min_length=3, max_length=255)
    passport_issue_date: date


class PersonalDataResponse(BaseModel):
    full_name: str | None
    phone: str | None
    passport_series: str | None
    passport_number: str | None
    passport_issued_by: str | None
    passport_issue_date: date | None

    model_config = ConfigDict(from_attributes=True)
