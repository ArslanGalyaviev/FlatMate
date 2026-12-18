from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from app.auth import get_current_user
from app.schemas import UserResponse
from app.schemas import PersonalData, PersonalDataResponse

from app.auth import create_access_token, hash_password, verify_password
from app.database import get_db
from app.models import User
from app.schemas import Token, UserLogin, UserRegister

router = APIRouter(tags=["Пользователи"])


@router.post("/register", response_model=Token)
def register(data: UserRegister, db: Session = Depends(get_db)):
    existing_user = db.query(User).filter(User.email == data.email).first()

    if existing_user:
        raise HTTPException(
            status_code=409, detail="Пользователь с таким email уже существует"
        )

    user = User(
        username=data.username,
        email=data.email,
        password_hash=hash_password(data.password),
        role=data.role,
    )

    db.add(user)
    db.commit()
    db.refresh(user)

    token = create_access_token(user.id, user.role)

    return Token(access_token=token)


@router.post("/login", response_model=Token)
def login(data: UserLogin, db: Session = Depends(get_db)):
    user = db.query(User).filter(User.email == data.email).first()

    if not user or not verify_password(data.password, user.password_hash):
        raise HTTPException(status_code=401, detail="Неверный email или пароль")

    token = create_access_token(user.id, user.role)

    return Token(access_token=token)


@router.get("/me", response_model=UserResponse)
def get_me(user: User = Depends(get_current_user)):
    return user


@router.get("/me/personal", response_model=PersonalDataResponse)
def get_personal_data(user: User = Depends(get_current_user)):
    return user


@router.put("/me/personal", response_model=PersonalDataResponse)
def update_personal_data(
    data: PersonalData,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    for key, value in data.model_dump().items():
        setattr(user, key, value)

    db.commit()
    db.refresh(user)

    return user
