from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.auth import get_current_owner
from app.database import get_db
from app.models import Flat, User
from app.schemas import FlatCreate, FlatResponse, OwnerFlatResponse

router = APIRouter(prefix="/flats", tags=["Квартиры"])


@router.post("", response_model=OwnerFlatResponse)
def create_flat(
    data: FlatCreate,
    db: Session = Depends(get_db),
    owner: User = Depends(get_current_owner),
):
    flat = Flat(**data.model_dump(), owner_id=owner.id)

    db.add(flat)
    db.commit()
    db.refresh(flat)

    return flat


@router.get("", response_model=list[FlatResponse])
def get_flats(
    city: str | None = None,
    min_price: int | None = None,
    max_price: int | None = None,
    min_square: int | None = None,
    rooms: int | None = None,
    shared_rent: bool | None = None,
    db: Session = Depends(get_db),
):
    query = db.query(Flat).filter(Flat.status == "verified")

    if city:
        query = query.filter(Flat.city.ilike(city))

    if min_price is not None:
        query = query.filter(Flat.price >= min_price)

    if max_price is not None:
        query = query.filter(Flat.price <= max_price)

    if min_square is not None:
        query = query.filter(Flat.square >= min_square)

    if rooms is not None:
        query = query.filter(Flat.rooms == rooms)

    if shared_rent is not None:
        query = query.filter(Flat.shared_rent == shared_rent)

    return query.order_by(Flat.id.desc()).all()


@router.get("/my", response_model=list[OwnerFlatResponse])
def get_my_flats(
    db: Session = Depends(get_db), owner: User = Depends(get_current_owner)
):
    return db.query(Flat).filter(Flat.owner_id == owner.id).all()


@router.get("/{flat_id}", response_model=FlatResponse)
def get_flat(flat_id: int, db: Session = Depends(get_db)):
    flat = db.query(Flat).filter(Flat.id == flat_id, Flat.status == "verified").first()

    if not flat:
        raise HTTPException(status_code=404, detail="Квартира не найдена")

    return flat


def get_owner_flat(flat_id: int, owner_id: int, db: Session):
    flat = db.get(Flat, flat_id)

    if not flat:
        raise HTTPException(status_code=404, detail="Квартира не найдена")

    if flat.owner_id != owner_id:
        raise HTTPException(status_code=403, detail="Это не ваше объявление")

    return flat


@router.put("/{flat_id}", response_model=OwnerFlatResponse)
def update_flat(
    flat_id: int,
    data: FlatCreate,
    db: Session = Depends(get_db),
    owner: User = Depends(get_current_owner),
):
    flat = get_owner_flat(flat_id, owner.id, db)

    for key, value in data.model_dump().items():
        setattr(flat, key, value)

    flat.status = "draft"
    flat.rejection_reason = None

    db.commit()
    db.refresh(flat)

    return flat


@router.delete("/{flat_id}")
def delete_flat(
    flat_id: int,
    db: Session = Depends(get_db),
    owner: User = Depends(get_current_owner),
):
    flat = get_owner_flat(flat_id, owner.id, db)

    db.delete(flat)
    db.commit()

    return {"message": "Объявление удалено"}
