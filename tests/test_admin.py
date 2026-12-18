def test_pending_flats(client, admin_headers, pending_flat):
    response = client.get("/admin/flats", headers=admin_headers)

    assert response.status_code == 200
    assert len(response.json()) == 1
    assert response.json()[0]["status"] == "pending"


def test_get_documents(client, admin_headers, pending_flat):
    response = client.get(
        f"/admin/flats/{pending_flat}/documents", headers=admin_headers
    )

    assert response.status_code == 200
    assert len(response.json()) == 2

    types = {doc["document_type"] for doc in response.json()}

    assert types == {"passport", "egrn"}


def test_verify_flat(client, admin_headers, pending_flat):
    response = client.patch(
        f"/admin/flats/{pending_flat}/verify", headers=admin_headers
    )

    assert response.status_code == 200

    catalog = client.get("/flats")

    assert len(catalog.json()) == 1
    assert catalog.json()[0]["status"] == "verified"


def test_reject_flat(client, admin_headers, owner_headers, pending_flat):
    response = client.patch(
        f"/admin/flats/{pending_flat}/reject",
        headers=admin_headers,
        params={"reason": "Ошибка в документах"},
    )

    assert response.status_code == 200

    flats = client.get("/flats/my", headers=owner_headers).json()

    assert flats[0]["status"] == "rejected"
    assert flats[0]["rejection_reason"] == "Ошибка в документах"


def test_empty_rejection_reason(client, admin_headers, pending_flat):
    response = client.patch(
        f"/admin/flats/{pending_flat}/reject",
        headers=admin_headers,
        params={"reason": " "},
    )

    assert response.status_code == 400


def test_verify_nonexistent_flat(client, admin_headers):
    response = client.patch("/admin/flats/999/verify", headers=admin_headers)

    assert response.status_code == 404


def test_verify_draft(client, admin_headers, draft_flat):
    response = client.patch(f"/admin/flats/{draft_flat}/verify", headers=admin_headers)

    assert response.status_code == 400


def test_repeated_verification(client, admin_headers, verified_flat):
    response = client.patch(
        f"/admin/flats/{verified_flat}/verify", headers=admin_headers
    )

    assert response.status_code == 400


def test_invalid_document(client, owner_headers, draft_flat, test_storage):
    files = {
        "passport": ("passport.txt", b"test", "text/plain"),
        "egrn": ("egrn.pdf", b"%PDF-1.4", "application/pdf"),
    }

    response = client.post(
        f"/flats/{draft_flat}/documents", headers=owner_headers, files=files
    )

    assert response.status_code == 400
