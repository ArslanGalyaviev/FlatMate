def test_create_application(client, tenant_headers, verified_flat):
    response = client.post(
        f"/applications/flats/{verified_flat}",
        headers=tenant_headers,
        json={"message": "Хочу снять квартиру"},
    )

    assert response.status_code == 200
    assert response.json()["status"] == "pending"


def test_duplicate_application(client, tenant_headers, verified_flat, application_id):
    response = client.post(
        f"/applications/flats/{verified_flat}",
        headers=tenant_headers,
        json={"message": "Повторная заявка"},
    )

    assert response.status_code == 409


def test_my_applications(client, tenant_headers, application_id):
    response = client.get("/applications/my", headers=tenant_headers)

    assert response.status_code == 200
    assert len(response.json()) == 1


def test_received_applications(client, owner_headers, application_id):
    response = client.get("/applications/received", headers=owner_headers)

    assert response.status_code == 200
    assert len(response.json()) == 1
    assert response.json()[0]["tenant_name"] == "Tenant"


def test_cancel_application(client, tenant_headers, application_id):
    response = client.patch(
        f"/applications/{application_id}/cancel", headers=tenant_headers
    )

    assert response.status_code == 200

    applications = client.get("/applications/my", headers=tenant_headers).json()

    assert applications[0]["status"] == "cancelled"


def test_accept_application(client, owner_headers, application_id):
    response = client.patch(
        f"/applications/{application_id}/accept", headers=owner_headers
    )

    assert response.status_code == 200

    catalog = client.get("/flats")

    assert catalog.json() == []


def test_reject_application(client, owner_headers, tenant_headers, application_id):
    response = client.patch(
        f"/applications/{application_id}/reject", headers=owner_headers
    )

    assert response.status_code == 200

    applications = client.get("/applications/my", headers=tenant_headers).json()

    assert applications[0]["status"] == "rejected"


def test_cannot_delete_occupied_flat(
    client, owner_headers, verified_flat, application_id
):
    accepted = client.patch(
        f"/applications/{application_id}/accept", headers=owner_headers
    )

    assert accepted.status_code == 200

    response = client.delete(f"/flats/{verified_flat}", headers=owner_headers)

    assert response.status_code == 409


def test_application_for_draft(client, tenant_headers, draft_flat):
    response = client.post(
        f"/applications/flats/{draft_flat}",
        headers=tenant_headers,
        json={"message": "Тест"},
    )

    assert response.status_code == 404


def test_owner_cannot_apply(client, owner_headers, verified_flat):
    response = client.post(
        f"/applications/flats/{verified_flat}",
        headers=owner_headers,
        json={"message": "Тест"},
    )

    assert response.status_code == 403
