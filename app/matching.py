from app.models import FlatProfile, TenantProfile


def calculate_matching(tenant: TenantProfile, flat: FlatProfile):
    score = 0
    mismatches = []

    if tenant.sleep_schedule == flat.sleep_schedule:
        score += 25
    else:
        mismatches.append("Разный режим дня")

    if tenant.smoking == flat.smoking:
        score += 20
    else:
        mismatches.append("Разное отношение к курению")

    if tenant.pets == flat.pets:
        score += 15
    else:
        mismatches.append("Различия в наличии домашних животных")

    difference = abs(tenant.cleanliness - flat.cleanliness)
    score += 20 - difference * 5

    if difference > 0:
        mismatches.append("Разный уровень чистоплотности")

    if tenant.guests == flat.guests:
        score += 10
    else:
        mismatches.append("Разная частота приглашения гостей")

    if tenant.noise == flat.noise:
        score += 10
    else:
        mismatches.append("Разный уровень шума")

    return {"score": score, "mismatches": mismatches}
