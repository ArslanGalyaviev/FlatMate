def test_register(client):
    response = client.post(
        "/register",
        json={
            "username": "Arslan",
            "email": "arslan@example.com",
            "password": "password123",
            "role": "tenant",
        },
    )

    assert response.status_code == 200
    assert "access_token" in response.json()


def test_duplicate_email(client, tenant_headers):
    response = client.post(
        "/register",
        json={
            "username": "Another",
            "email": "tenant@example.com",
            "password": "password123",
            "role": "tenant",
        },
    )

    assert response.status_code == 409


def test_register_admin(client):
    response = client.post(
        "/register",
        json={
            "username": "Admin",
            "email": "admin@example.com",
            "password": "password123",
            "role": "admin",
        },
    )

    assert response.status_code == 422


def test_short_password(client):
    response = client.post(
        "/register",
        json={
            "username": "Arslan",
            "email": "arslan@example.com",
            "password": "123",
            "role": "tenant",
        },
    )

    assert response.status_code == 422


def test_login(client, tenant_headers):
    response = client.post(
        "/login", json={"email": "tenant@example.com", "password": "password123"}
    )

    assert response.status_code == 200
    assert "access_token" in response.json()


def test_wrong_password(client, tenant_headers):
    response = client.post(
        "/login", json={"email": "tenant@example.com", "password": "wrongpassword"}
    )

    assert response.status_code == 401


def test_get_current_user(client, tenant_headers):
    response = client.get("/me", headers=tenant_headers)

    assert response.status_code == 200
    assert response.json()["role"] == "tenant"
    assert "password_hash" not in response.json()


def test_invalid_token(client):
    response = client.get("/me", headers={"Authorization": "Bearer invalid_token"})

    assert response.status_code == 401


def test_tenant_admin_access(client, tenant_headers):
    response = client.get("/admin/flats", headers=tenant_headers)

    assert response.status_code == 403
