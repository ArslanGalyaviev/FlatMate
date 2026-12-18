from app.matching import calculate_matching
from app.models import TenantProfile, FlatProfile

profile = {
    "sleep_schedule": "late",
    "smoking": False,
    "pets": False,
    "cleanliness": 5,
    "guests": "sometimes",
    "noise": "quiet",
}


def test_full_matching():
    tenant = TenantProfile(**profile)
    flat = FlatProfile(**profile)

    result = calculate_matching(tenant, flat)

    assert result["score"] == 100
    assert result["mismatches"] == []


def test_partial_matching():
    tenant = TenantProfile(**profile)
    flat = FlatProfile(**profile)

    flat.smoking = True
    flat.cleanliness = 4

    result = calculate_matching(tenant, flat)

    assert result["score"] == 75
    assert len(result["mismatches"]) == 2


def test_zero_matching():
    tenant = TenantProfile(**profile)

    flat = FlatProfile(
        sleep_schedule="early",
        smoking=True,
        pets=True,
        cleanliness=1,
        guests="often",
        noise="loud",
    )

    result = calculate_matching(tenant, flat)

    assert result["score"] == 0
    assert len(result["mismatches"]) == 6


def test_create_profile(client, tenant_headers):
    response = client.put("/matching/profile", json=profile, headers=tenant_headers)

    assert response.status_code == 200
    assert response.json()["cleanliness"] == 5


def test_invalid_cleanliness(client, tenant_headers):
    data = profile.copy()
    data["cleanliness"] = 10

    response = client.put("/matching/profile", json=data, headers=tenant_headers)

    assert response.status_code == 422


def test_empty_profile(client, tenant_headers):
    response = client.get("/matching/profile", headers=tenant_headers)

    assert response.status_code == 404
