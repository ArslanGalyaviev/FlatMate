from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.auth import get_current_owner, get_current_tenant
from app.database import get_db
from app.models import Application, Flat, User
from app.schemas import ApplicationCreate, ApplicationResponse
from app.schemas import ReceivedApplicationResponse

router = APIRouter(prefix="/applications", tags=["Заявки"])


@router.post("/flats/{flat_id}", response_model=ApplicationResponse)
def create_application(
    flat_id: int,
    data: ApplicationCreate,
    db: Session = Depends(get_db),
    tenant: User = Depends(get_current_tenant),
):
    flat = db.get(Flat, flat_id, with_for_update=True)

    if not flat or flat.status != "verified":
        raise HTTPException(404, "Квартира не найдена")

    accepted = (
        db.query(Application)
        .filter(Application.flat_id == flat_id, Application.status == "accepted")
        .first()
    )

    if accepted:
        raise HTTPException(409, "Квартира уже занята")

    existing = (
        db.query(Application)
        .filter(
            Application.flat_id == flat_id,
            Application.tenant_id == tenant.id,
            Application.status == "pending",
        )
        .first()
    )

    if existing:
        raise HTTPException(409, "Вы уже отправили заявку")

    application = Application(
        flat_id=flat_id, tenant_id=tenant.id, message=data.message
    )

    db.add(application)
    db.commit()
    db.refresh(application)

    return application


@router.get("/my", response_model=list[ApplicationResponse])
def get_my_applications(
    db: Session = Depends(get_db), tenant: User = Depends(get_current_tenant)
):
    return (
        db.query(Application)
        .filter(Application.tenant_id == tenant.id)
        .order_by(Application.created_at.desc())
        .all()
    )


@router.get("/received", response_model=list[ReceivedApplicationResponse])
def get_received_applications(
    db: Session = Depends(get_db), owner: User = Depends(get_current_owner)
):
    applications = (
        db.query(Application, User.username)
        .join(Flat, Application.flat_id == Flat.id)
        .join(User, Application.tenant_id == User.id)
        .filter(Flat.owner_id == owner.id)
        .order_by(Application.created_at.desc())
        .all()
    )

    result = []

    for application, username in applications:
        result.append(
            {
                "id": application.id,
                "flat_id": application.flat_id,
                "tenant_id": application.tenant_id,
                "tenant_name": username,
                "message": application.message,
                "status": application.status,
                "created_at": application.created_at,
            }
        )

    return result


@router.patch("/{application_id}/cancel")
def cancel_application(
    application_id: int,
    db: Session = Depends(get_db),
    tenant: User = Depends(get_current_tenant),
):
    application = db.get(Application, application_id, with_for_update=True)

    if not application or application.tenant_id != tenant.id:
        raise HTTPException(404, "Заявка не найдена")

    if application.status != "pending":
        raise HTTPException(400, "Заявку нельзя отменить")

    application.status = "cancelled"
    db.commit()

    return {"message": "Заявка отменена"}


@router.patch("/{application_id}/accept")
def accept_application(
    application_id: int,
    db: Session = Depends(get_db),
    owner: User = Depends(get_current_owner),
):
    application = db.get(Application, application_id)

    if not application:
        raise HTTPException(404, "Заявка не найдена")

    flat = db.get(Flat, application.flat_id, with_for_update=True)

    if not flat or flat.owner_id != owner.id:
        raise HTTPException(403, "Нет доступа к заявке")

    if flat.status != "verified":
        raise HTTPException(400, "Квартира не прошла проверку")

    db.refresh(application, with_for_update=True)

    if application.status != "pending":
        raise HTTPException(400, "Заявка уже обработана")

    application.status = "accepted"

    db.query(Application).filter(
        Application.flat_id == flat.id,
        Application.id != application.id,
        Application.status == "pending",
    ).update({"status": "rejected"})

    db.commit()

    return {"message": "Заявка принята"}


@router.patch("/{application_id}/reject")
def reject_application(
    application_id: int,
    db: Session = Depends(get_db),
    owner: User = Depends(get_current_owner),
):
    application = db.get(Application, application_id, with_for_update=True)

    if not application:
        raise HTTPException(404, "Заявка не найдена")

    flat = db.get(Flat, application.flat_id)

    if flat.owner_id != owner.id:
        raise HTTPException(403, "Нет доступа к заявке")

    if application.status != "pending":
        raise HTTPException(400, "Заявка уже обработана")

    application.status = "rejected"
    db.commit()

    return {"message": "Заявка отклонена"}
