personal_data = {
    "full_name": "Иванов Иван Иванович",
    "phone": "+70000000001",
    "passport_series": "0000",
    "passport_number": "000001",
    "passport_issued_by": "Тестовое отделение МВД",
    "passport_issue_date": "2020-05-15",
}


def test_contract_before_acceptance(client, tenant_headers, application_id):
    response = client.get(f"/contracts/{application_id}", headers=tenant_headers)

    assert response.status_code == 400


def test_contract_without_personal_data(
    client, owner_headers, tenant_headers, application_id
):
    client.patch(f"/applications/{application_id}/accept", headers=owner_headers)

    response = client.get(f"/contracts/{application_id}", headers=tenant_headers)

    assert response.status_code == 400
    assert "не заполнил" in response.json()["detail"]


def test_generate_contract(client, owner_headers, tenant_headers, application_id):
    tenant_data = personal_data.copy()
    tenant_data["full_name"] = "Петров Пётр Петрович"
    tenant_data["passport_number"] = "000002"

    owner = client.put("/me/personal", headers=owner_headers, json=personal_data)

    tenant = client.put("/me/personal", headers=tenant_headers, json=tenant_data)

    assert owner.status_code == 200
    assert tenant.status_code == 200

    accepted = client.patch(
        f"/applications/{application_id}/accept", headers=owner_headers
    )

    assert accepted.status_code == 200

    for headers in [tenant_headers, owner_headers]:
        response = client.get(f"/contracts/{application_id}", headers=headers)

        assert response.status_code == 200
        assert response.headers["content-type"] == "application/pdf"
        assert response.content.startswith(b"%PDF")
        assert len(response.content) > 1000


def test_contract_access_denied(client, admin_headers, application_id):
    response = client.get(f"/contracts/{application_id}", headers=admin_headers)

    assert response.status_code == 403


def test_nonexistent_contract(client, tenant_headers):
    response = client.get("/contracts/999999", headers=tenant_headers)

    assert response.status_code == 404


def test_personal_data(client, tenant_headers):
    response = client.put("/me/personal", headers=tenant_headers, json=personal_data)

    assert response.status_code == 200

    response = client.get("/me/personal", headers=tenant_headers)

    assert response.json()["full_name"] == personal_data["full_name"]
