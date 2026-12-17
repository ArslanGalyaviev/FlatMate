from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.auth import get_current_owner, get_current_tenant
from app.database import get_db
from app.matching import calculate_matching
from app.models import Flat, FlatProfile, TenantProfile, User
from app.routers.flats import get_owner_flat
from app.schemas import MatchingResponse, ProfileData

router = APIRouter(prefix="/matching", tags=["Совместимость"])


@router.put("/profile", response_model=ProfileData)
def save_profile(
    data: ProfileData,
    db: Session = Depends(get_db),
    tenant: User = Depends(get_current_tenant),
):
    profile = db.query(TenantProfile).filter(TenantProfile.user_id == tenant.id).first()

    if not profile:
        profile = TenantProfile(user_id=tenant.id)
        db.add(profile)

    for key, value in data.model_dump().items():
        setattr(profile, key, value)

    db.commit()
    db.refresh(profile)

    return profile


@router.get("/profile", response_model=ProfileData)
def get_profile(
    db: Session = Depends(get_db), tenant: User = Depends(get_current_tenant)
):
    profile = db.query(TenantProfile).filter(TenantProfile.user_id == tenant.id).first()

    if not profile:
        raise HTTPException(404, "Анкета не заполнена")

    return profile


@router.put("/flats/{flat_id}", response_model=ProfileData)
def save_flat_profile(
    flat_id: int,
    data: ProfileData,
    db: Session = Depends(get_db),
    owner: User = Depends(get_current_owner),
):
    flat = get_owner_flat(flat_id, owner.id, db)

    if not flat.shared_rent:
        raise HTTPException(400, "Квартира не предполагает совместную аренду")

    profile = db.query(FlatProfile).filter(FlatProfile.flat_id == flat_id).first()

    if not profile:
        profile = FlatProfile(flat_id=flat_id)
        db.add(profile)

    for key, value in data.model_dump().items():
        setattr(profile, key, value)

    db.commit()
    db.refresh(profile)

    return profile


@router.get("/flats/{flat_id}", response_model=ProfileData)
def get_flat_profile(
    flat_id: int,
    db: Session = Depends(get_db),
    owner: User = Depends(get_current_owner),
):
    get_owner_flat(flat_id, owner.id, db)

    profile = db.query(FlatProfile).filter(FlatProfile.flat_id == flat_id).first()

    if not profile:
        raise HTTPException(404, "Анкета квартиры не заполнена")

    return profile


@router.get("/flats/{flat_id}/score", response_model=MatchingResponse)
def get_matching_score(
    flat_id: int,
    db: Session = Depends(get_db),
    tenant: User = Depends(get_current_tenant),
):
    flat = db.get(Flat, flat_id)

    if not flat or flat.status != "verified":
        raise HTTPException(404, "Квартира не найдена")

    if not flat.shared_rent:
        raise HTTPException(400, "Квартира не предполагает совместную аренду")

    tenant_profile = (
        db.query(TenantProfile).filter(TenantProfile.user_id == tenant.id).first()
    )

    if not tenant_profile:
        raise HTTPException(400, "Сначала заполните анкету")

    flat_profile = db.query(FlatProfile).filter(FlatProfile.flat_id == flat_id).first()

    if not flat_profile:
        raise HTTPException(404, "Анкета квартиры не заполнена")

    return calculate_matching(tenant_profile, flat_profile)
