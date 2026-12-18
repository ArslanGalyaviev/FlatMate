flat_data = {
    "title": "Тестовая квартира",
    "city": "Москва",
    "address": "ул. Примерная, 10",
    "price": 65000,
    "square": 58,
    "rooms": 2,
    "floor": 5,
    "total_floors": 12,
    "shared_rent": True,
}


def test_create_flat(client, owner_headers):
    response = client.post("/flats", json=flat_data, headers=owner_headers)

    assert response.status_code == 200
    assert response.json()["status"] == "draft"
    assert response.json()["price"] == 65000


def test_tenant_cannot_create_flat(client, tenant_headers):
    response = client.post("/flats", json=flat_data, headers=tenant_headers)

    assert response.status_code == 403


def test_negative_price(client, owner_headers):
    data = flat_data.copy()
    data["price"] = -1000

    response = client.post("/flats", json=data, headers=owner_headers)

    assert response.status_code == 422


def test_empty_catalog(client):
    response = client.get("/flats")

    assert response.status_code == 200
    assert response.json() == []


def test_draft_not_visible(client, owner_headers):
    client.post("/flats", json=flat_data, headers=owner_headers)

    response = client.get("/flats")

    assert response.json() == []


def test_owner_flats(client, owner_headers):
    client.post("/flats", json=flat_data, headers=owner_headers)

    response = client.get("/flats/my", headers=owner_headers)

    assert response.status_code == 200
    assert len(response.json()) == 1


def test_update_flat(client, owner_headers):
    response = client.post("/flats", json=flat_data, headers=owner_headers)

    flat_id = response.json()["id"]

    data = flat_data.copy()
    data["price"] = 70000

    response = client.put(f"/flats/{flat_id}", json=data, headers=owner_headers)

    assert response.status_code == 200
    assert response.json()["price"] == 70000


def test_delete_flat(client, owner_headers):
    response = client.post("/flats", json=flat_data, headers=owner_headers)

    flat_id = response.json()["id"]

    response = client.delete(f"/flats/{flat_id}", headers=owner_headers)

    assert response.status_code == 200

    response = client.get("/flats/my", headers=owner_headers)

    assert response.json() == []


def test_nonexistent_flat(client):
    response = client.get("/flats/999999")

    assert response.status_code == 404
