import pytest
import boto3

from moto import mock_aws

from app import storage
from app.auth import create_access_token
from app.models import User
from fastapi import FastAPI
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.database import Base, get_db
from app.routers import users, flats, applications, matching, admin, contracts


@pytest.fixture
def db():
    engine = create_engine(
        "sqlite://", connect_args={"check_same_thread": False}, poolclass=StaticPool
    )

    Base.metadata.create_all(bind=engine)

    session = sessionmaker(bind=engine)()

    yield session

    session.close()
    engine.dispose()


@pytest.fixture
def client(db):
    app = FastAPI()

    app.include_router(users.router)
    app.include_router(flats.router)
    app.include_router(applications.router)
    app.include_router(matching.router)
    app.include_router(admin.router)
    app.include_router(contracts.router)

    def override_db():
        yield db

    app.dependency_overrides[get_db] = override_db

    with TestClient(app) as test_client:
        yield test_client


@pytest.fixture
def tenant_headers(client):
    response = client.post(
        "/register",
        json={
            "username": "Tenant",
            "email": "tenant@example.com",
            "password": "password123",
            "role": "tenant",
        },
    )

    token = response.json()["access_token"]

    return {"Authorization": f"Bearer {token}"}


@pytest.fixture
def owner_headers(client):
    response = client.post(
        "/register",
        json={
            "username": "Owner",
            "email": "owner@example.com",
            "password": "password123",
            "role": "owner",
        },
    )

    token = response.json()["access_token"]

    return {"Authorization": f"Bearer {token}"}


@pytest.fixture
def admin_headers(db):
    admin_user = User(
        username="Admin", email="admin@example.com", password_hash="test", role="admin"
    )

    db.add(admin_user)
    db.commit()

    token = create_access_token(admin_user.id, admin_user.role)

    return {"Authorization": f"Bearer {token}"}


@pytest.fixture
def test_storage(monkeypatch, tmp_path):
    with mock_aws():
        s3 = boto3.client(
            "s3",
            region_name="us-east-1",
            aws_access_key_id="testing",
            aws_secret_access_key="testing",
        )

        monkeypatch.setattr(storage, "s3", s3)
        monkeypatch.setattr(admin, "s3", s3)
        monkeypatch.setattr(storage, "BACKUP_DIR", tmp_path)

        storage.create_buckets()

        yield s3


@pytest.fixture
def draft_flat(client, owner_headers):
    response = client.post(
        "/flats",
        headers=owner_headers,
        json={
            "title": "Тестовая квартира",
            "city": "Москва",
            "address": "ул. Примерная, 10",
            "price": 65000,
            "square": 58,
            "rooms": 2,
            "floor": 5,
            "total_floors": 12,
            "shared_rent": True,
        },
    )

    assert response.status_code == 200

    return response.json()["id"]


@pytest.fixture
def pending_flat(client, owner_headers, draft_flat, test_storage):
    files = {
        "passport": ("passport.pdf", b"%PDF-1.4 test", "application/pdf"),
        "egrn": ("egrn.pdf", b"%PDF-1.4 test", "application/pdf"),
    }

    response = client.post(
        f"/flats/{draft_flat}/documents", headers=owner_headers, files=files
    )

    assert response.status_code == 200

    return draft_flat


@pytest.fixture
def verified_flat(client, admin_headers, pending_flat):
    response = client.patch(
        f"/admin/flats/{pending_flat}/verify", headers=admin_headers
    )

    assert response.status_code == 200

    return pending_flat


@pytest.fixture
def application_id(client, verified_flat, tenant_headers):
    response = client.post(
        f"/applications/flats/{verified_flat}",
        headers=tenant_headers,
        json={"message": "Хочу снять квартиру"},
    )

    assert response.status_code == 200

    return response.json()["id"]
