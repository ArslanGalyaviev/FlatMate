from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from fastapi import File, UploadFile
from PIL import Image, UnidentifiedImageError
from app.models import Document
from app.storage import DOCUMENTS_BUCKET
from app.models import Application
import logging

from botocore.exceptions import BotoCoreError, ClientError

from app.models import FlatPhoto
from app.storage import PHOTOS_BUCKET, upload_file, get_file_url, delete_file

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
    occupied_flats = db.query(Application.flat_id).filter(
        Application.status == "accepted"
    )

    query = db.query(Flat).filter(
        Flat.status == "verified", Flat.id.notin_(occupied_flats)
    )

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


def check_flat_available(flat: Flat, db: Session):
    db.refresh(flat, with_for_update=True)

    accepted = (
        db.query(Application)
        .filter(Application.flat_id == flat.id, Application.status == "accepted")
        .first()
    )

    if accepted:
        raise HTTPException(
            status_code=409,
            detail="Нельзя изменить или удалить квартиру с принятой заявкой",
        )


@router.put("/{flat_id}", response_model=OwnerFlatResponse)
def update_flat(
    flat_id: int,
    data: FlatCreate,
    db: Session = Depends(get_db),
    owner: User = Depends(get_current_owner),
):
    flat = get_owner_flat(flat_id, owner.id, db)

    check_flat_available(flat, db)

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

    check_flat_available(flat, db)

    photos = db.query(FlatPhoto).filter(FlatPhoto.flat_id == flat_id).all()

    documents = db.query(Document).filter(Document.flat_id == flat_id).all()

    photo_keys = [photo.file_key for photo in photos]
    document_keys = [document.file_key for document in documents]

    db.delete(flat)
    db.commit()

    for key in photo_keys:
        try:
            delete_file(PHOTOS_BUCKET, key)
        except (BotoCoreError, ClientError, OSError):
            logging.exception("Ошибка удаления фотографии")

    for key in document_keys:
        try:
            delete_file(DOCUMENTS_BUCKET, key)
        except (BotoCoreError, ClientError, OSError):
            logging.exception("Ошибка удаления документа")

    return {"message": "Объявление удалено"}


@router.post("/{flat_id}/photos")
def upload_photo(
    flat_id: int,
    file: UploadFile = File(...),
    db: Session = Depends(get_db),
    owner: User = Depends(get_current_owner),
):
    get_owner_flat(flat_id, owner.id, db)

    if file.size is None or file.size > 10 * 1024 * 1024:
        raise HTTPException(400, "Максимальный размер файла — 10 МБ")

    try:
        image = Image.open(file.file)
        image_format = image.format
        image.verify()
    except (UnidentifiedImageError, OSError, Image.DecompressionBombError):
        raise HTTPException(400, "Некорректное изображение")

    if image_format not in ["JPEG", "PNG"]:
        raise HTTPException(400, "Разрешены только JPG и PNG")

    file.file.seek(0)

    extension = "jpg" if image_format == "JPEG" else "png"
    file_key = upload_file(file.file, PHOTOS_BUCKET, extension)

    photo = FlatPhoto(flat_id=flat_id, file_key=file_key)

    db.add(photo)
    db.commit()
    db.refresh(photo)

    return {"id": photo.id, "url": get_file_url(PHOTOS_BUCKET, photo.file_key)}


@router.delete("/{flat_id}/photos/{photo_id}")
def delete_photo(
    flat_id: int,
    photo_id: int,
    db: Session = Depends(get_db),
    owner: User = Depends(get_current_owner),
):
    get_owner_flat(flat_id, owner.id, db)

    photo = (
        db.query(FlatPhoto)
        .filter(FlatPhoto.id == photo_id, FlatPhoto.flat_id == flat_id)
        .first()
    )

    if not photo:
        raise HTTPException(404, "Фотография не найдена")

    delete_file(PHOTOS_BUCKET, photo.file_key)

    db.delete(photo)
    db.commit()

    return {"message": "Фотография удалена"}


@router.get("/{flat_id}/photos")
def get_photos(flat_id: int, db: Session = Depends(get_db)):
    flat = db.get(Flat, flat_id)

    if not flat or flat.status != "verified":
        raise HTTPException(404, "Квартира не найдена")

    photos = db.query(FlatPhoto).filter(FlatPhoto.flat_id == flat_id).all()

    return [
        {"id": photo.id, "url": get_file_url(PHOTOS_BUCKET, photo.file_key)}
        for photo in photos
    ]


@router.post("/{flat_id}/documents")
def upload_documents(
    flat_id: int,
    passport: UploadFile = File(...),
    egrn: UploadFile = File(...),
    db: Session = Depends(get_db),
    owner: User = Depends(get_current_owner),
):
    flat = get_owner_flat(flat_id, owner.id, db)

    if flat.status not in ["draft", "rejected"]:
        raise HTTPException(400, "Объявление уже отправлено на проверку")

    files = {"passport": passport, "egrn": egrn}

    extensions = {}

    for name, file in files.items():
        if file.size is None or file.size >= 10 * 1024 * 1024:
            raise HTTPException(400, "Размер файла должен быть меньше 10 МБ")

        header = file.file.read(5)
        file.file.seek(0)

        if header == b"%PDF-":
            extensions[name] = "pdf"
        elif header.startswith(b"\xff\xd8\xff"):
            extensions[name] = "jpg"
        else:
            raise HTTPException(400, "Разрешены только PDF и JPG")

    old_documents = db.query(Document).filter(Document.flat_id == flat_id).all()

    old_keys = [document.file_key for document in old_documents]

    for document in old_documents:
        db.delete(document)

    for name, file in files.items():
        file_key = upload_file(file.file, DOCUMENTS_BUCKET, extensions[name])

        document = Document(flat_id=flat_id, document_type=name, file_key=file_key)

        db.add(document)

    flat.status = "pending"
    flat.rejection_reason = None

    db.commit()

    for key in old_keys:
        delete_file(DOCUMENTS_BUCKET, key)

    return {"message": "Объявление отправлено на проверку"}


@router.get("/my/{flat_id}/photos")
def get_owner_photos(
    flat_id: int,
    db: Session = Depends(get_db),
    owner: User = Depends(get_current_owner),
):
    get_owner_flat(flat_id, owner.id, db)

    photos = db.query(FlatPhoto).filter(FlatPhoto.flat_id == flat_id).all()

    return [
        {"id": photo.id, "url": get_file_url(PHOTOS_BUCKET, photo.file_key)}
        for photo in photos
    ]
