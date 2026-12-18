from fastapi import APIRouter, Depends, HTTPException, Response
from sqlalchemy.orm import Session

from app.auth import get_current_user
from app.contracts import generate_contract
from app.database import get_db
from app.models import Application, Flat, User

router = APIRouter(prefix="/contracts", tags=["Договоры"])


def check_personal_data(user: User, role: str):
    fields = {
        "full_name": "ФИО",
        "phone": "Телефон",
        "passport_series": "Серия паспорта",
        "passport_number": "Номер паспорта",
        "passport_issued_by": "Кем выдан паспорт",
        "passport_issue_date": "Дата выдачи паспорта",
    }

    missing = []

    for field, name in fields.items():
        if not getattr(user, field):
            missing.append(name)

    if missing:
        raise HTTPException(
            status_code=400, detail=f"{role} не заполнил поля: {', '.join(missing)}"
        )


@router.get("/{application_id}")
def download_contract(
    application_id: int,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    application = db.get(Application, application_id)

    if not application:
        raise HTTPException(404, "Заявка не найдена")

    flat = db.get(Flat, application.flat_id)

    if user.id not in [flat.owner_id, application.tenant_id]:
        raise HTTPException(403, "Нет доступа к договору")

    if application.status != "accepted":
        raise HTTPException(400, "Заявка ещё не принята")

    if flat.status != "verified":
        raise HTTPException(400, "Квартира не прошла проверку")

    owner = db.get(User, flat.owner_id)
    tenant = db.get(User, application.tenant_id)

    check_personal_data(owner, "Собственник")
    check_personal_data(tenant, "Арендатор")

    pdf = generate_contract(owner, tenant, flat, application.id)

    return Response(
        content=pdf,
        media_type="application/pdf",
        headers={
            "Content-Disposition": f'attachment; filename="contract_{application_id}.pdf"',
            "Cache-Control": "no-store",
        },
    )
