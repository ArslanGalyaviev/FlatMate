from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from botocore.exceptions import BotoCoreError, ClientError

from app.auth import get_current_admin
from app.database import get_db
from app.models import Document, Flat
from app.schemas import FlatResponse
from app.storage import DOCUMENTS_BUCKET, get_file_url, s3

router = APIRouter(
    prefix="/admin", tags=["Администратор"], dependencies=[Depends(get_current_admin)]
)


@router.get("/flats", response_model=list[FlatResponse])
def get_pending_flats(db: Session = Depends(get_db)):
    return db.query(Flat).filter(Flat.status == "pending").all()


@router.get("/flats/{flat_id}/documents")
def get_documents(flat_id: int, db: Session = Depends(get_db)):
    flat = db.get(Flat, flat_id)

    if not flat:
        raise HTTPException(404, "Квартира не найдена")

    documents = db.query(Document).filter(Document.flat_id == flat_id).all()

    return [
        {
            "document_type": document.document_type,
            "url": get_file_url(DOCUMENTS_BUCKET, document.file_key),
        }
        for document in documents
    ]


@router.patch("/flats/{flat_id}/verify")
def verify_flat(flat_id: int, db: Session = Depends(get_db)):
    flat = db.get(Flat, flat_id, with_for_update=True)

    if not flat:
        raise HTTPException(404, "Квартира не найдена")

    if flat.status != "pending":
        raise HTTPException(400, "Квартира не находится на проверке")

    documents = db.query(Document).filter(Document.flat_id == flat_id).all()

    document_types = {doc.document_type for doc in documents}

    if not {"passport", "egrn"}.issubset(document_types):
        raise HTTPException(400, "Загружены не все документы")

    for document in documents:
        try:
            s3.head_object(Bucket=DOCUMENTS_BUCKET, Key=document.file_key)

        except ClientError as error:
            if error.response["ResponseMetadata"]["HTTPStatusCode"] == 404:
                raise HTTPException(400, "Файл документа не найден")

            raise HTTPException(503, "Ошибка хранилища документов")

        except BotoCoreError:
            raise HTTPException(503, "Хранилище временно недоступно")

    flat.status = "verified"
    flat.rejection_reason = None

    db.commit()

    return {"message": "Объявление подтверждено"}


@router.patch("/flats/{flat_id}/reject")
def reject_flat(flat_id: int, reason: str, db: Session = Depends(get_db)):
    flat = db.get(Flat, flat_id)

    if not flat:
        raise HTTPException(404, "Квартира не найдена")

    if flat.status != "pending":
        raise HTTPException(400, "Объявление не находится на проверке")

    if not reason.strip():
        raise HTTPException(400, "Укажите причину отклонения")

    flat.status = "rejected"
    flat.rejection_reason = reason

    db.commit()

    return {"message": "Объявление отклонено"}
