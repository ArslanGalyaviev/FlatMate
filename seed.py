from datetime import date
from getpass import getpass
from pathlib import Path
from urllib.request import urlopen
from io import BytesIO

from PIL import Image

from app.auth import hash_password, verify_password
from app.database import SessionLocal
from app.models import User, Flat, FlatPhoto, FlatProfile
from app.storage import s3, PHOTOS_BUCKET, create_buckets

images_dir = Path("demo_images")
images_dir.mkdir(exist_ok=True)

create_buckets()

db = SessionLocal()

email = "owner@flatmate.ru"

owner = db.query(User).filter(User.email == email).first()

password = getpass("Пароль тестового собственника: ")

if not owner:
    if len(password) < 8:
        raise ValueError("Пароль должен содержать минимум 8 символов")

    owner = User(
        username="Александр",
        email=email,
        password_hash=hash_password(password),
        role="owner",
        full_name="Иванов Александр Сергеевич",
        phone="+70000000001",
        passport_series="0000",
        passport_number="000001",
        passport_issued_by="Тестовое отделение МВД",
        passport_issue_date=date(2020, 5, 15),
    )

    db.add(owner)
    db.commit()
    db.refresh(owner)

    print("Собственник создан")

elif owner.role != "owner" or not verify_password(password, owner.password_hash):
    raise ValueError("Проверьте аккаунт и пароль собственника")


flats = [
    {
        "title": "Уютная студия рядом с метро",
        "address": "ул. Академика Янгеля, 12",
        "price": 42000,
        "square": 27,
        "rooms": 0,
        "floor": 8,
        "total_floors": 17,
        "shared_rent": False,
        "description": "Светлая студия с современным ремонтом. "
        "Вся необходимая мебель и бытовая техника. "
        "До метро 5 минут пешком.",
        "photo": "1522708323590-d24dbb6b0267",
    },
    {
        "title": "Двухкомнатная квартира у парка",
        "address": "ул. Профсоюзная, 58",
        "price": 58000,
        "square": 56,
        "rooms": 2,
        "floor": 5,
        "total_floors": 12,
        "shared_rent": True,
        "description": "Просторная квартира с двумя изолированными "
        "комнатами. Рядом парк, магазины и метро. "
        "Ищем спокойного соседа.",
        "photo": "1600210492486-724fe5c67fb0",
    },
    {
        "title": "Современная квартира на Ходынке",
        "address": "Ходынский бульвар, 20",
        "price": 85000,
        "square": 46,
        "rooms": 1,
        "floor": 15,
        "total_floors": 25,
        "shared_rent": False,
        "description": "Современный жилой комплекс с закрытым двором. "
        "Панорамные окна и прекрасный вид на город.",
        "photo": "1600607687939-ce8a6c25118c",
    },
    {
        "title": "Просторная трёхкомнатная квартира",
        "address": "Ленинский проспект, 95",
        "price": 95000,
        "square": 84,
        "rooms": 3,
        "floor": 7,
        "total_floors": 16,
        "shared_rent": True,
        "description": "Три просторные комнаты, большая кухня "
        "и два санузла. Отличный вариант для студентов.",
        "photo": "1600566753086-00f18fb6b3ea",
    },
    {
        "title": "Студия в скандинавском стиле",
        "address": "ул. Лобачевского, 118",
        "price": 49000,
        "square": 31,
        "rooms": 0,
        "floor": 11,
        "total_floors": 22,
        "shared_rent": False,
        "description": "Минималистичный интерьер, светлые стены "
        "и удобное рабочее место. Новый жилой комплекс.",
        "photo": "1493809842364-78817add7ffb",
    },
    {
        "title": "Квартира рядом с МГУ",
        "address": "Ломоносовский проспект, 25",
        "price": 68000,
        "square": 62,
        "rooms": 2,
        "floor": 4,
        "total_floors": 9,
        "shared_rent": True,
        "description": "Две отдельные комнаты рядом с университетом. "
        "Подходит для совместного проживания студентов.",
        "photo": "1502672260266-1c1ef2d93688",
    },
    {
        "title": "Светлая квартира в центре Москвы",
        "address": "ул. Большая Ордынка, 34",
        "price": 125000,
        "square": 72,
        "rooms": 2,
        "floor": 6,
        "total_floors": 8,
        "shared_rent": False,
        "description": "Дизайнерский ремонт, высокие потолки "
        "и тихий внутренний двор в центре города.",
        "photo": "1600607687920-4e2a09cf159d",
    },
    {
        "title": "Квартира для совместной аренды",
        "address": "ул. Миклухо-Маклая, 43",
        "price": 54000,
        "square": 52,
        "rooms": 2,
        "floor": 9,
        "total_floors": 14,
        "shared_rent": True,
        "description": "Уютная квартира в зелёном районе. "
        "Есть всё необходимое для комфортной жизни.",
        "photo": "1600047509807-ba8f99d2cdde",
    },
    {
        "title": "Однокомнатная квартира в Строгино",
        "address": "Строгинский бульвар, 14",
        "price": 52000,
        "square": 39,
        "rooms": 1,
        "floor": 12,
        "total_floors": 17,
        "shared_rent": False,
        "description": "Квартира с видом на реку. "
        "Рядом набережная, спортивные площадки и метро.",
        "photo": "1560448204-e02f11c3d0e2",
    },
    {
        "title": "Трёхкомнатная квартира в Сокольниках",
        "address": "ул. Русаковская, 29",
        "price": 88000,
        "square": 78,
        "rooms": 3,
        "floor": 6,
        "total_floors": 12,
        "shared_rent": True,
        "description": "Квартира рядом с парком Сокольники. "
        "Три изолированные комнаты и просторная кухня.",
        "photo": "1600121848594-d8644e57abab",
    },
    {
        "title": "Апартаменты с панорамными окнами",
        "address": "Пресненская набережная, 8",
        "price": 145000,
        "square": 65,
        "rooms": 2,
        "floor": 32,
        "total_floors": 60,
        "shared_rent": False,
        "description": "Современные апартаменты с видом на Москву. "
        "Премиальная отделка и дизайнерская мебель.",
        "photo": "1600607687644-c7171b42498f",
    },
    {
        "title": "Двухкомнатная квартира в Раменках",
        "address": "Мичуринский проспект, 36",
        "price": 65000,
        "square": 58,
        "rooms": 2,
        "floor": 10,
        "total_floors": 18,
        "shared_rent": True,
        "description": "Светлая квартира с новым ремонтом. "
        "Ищем соседа для совместной аренды. "
        "Рядом метро, кафе и продуктовые магазины.",
        "photo": "1600607688969-a5bfcd646154",
    },
]


profiles = [
    ("early", False, False, 5, "rarely", "quiet"),
    ("late", False, True, 4, "sometimes", "moderate"),
    ("mixed", True, False, 3, "often", "loud"),
    ("late", False, False, 5, "sometimes", "quiet"),
    ("early", False, True, 4, "rarely", "moderate"),
    ("mixed", False, False, 4, "sometimes", "quiet"),
]


def download_photo(photo_id):
    path = images_dir / f"{photo_id}.jpg"

    if not path.exists():
        url = (
            f"https://images.unsplash.com/photo-{photo_id}"
            "?w=1200&h=800&fit=crop&fm=jpg&q=85"
        )

        with urlopen(url, timeout=15) as response:
            content = response.read()

        with Image.open(BytesIO(content)) as image:
            image.convert("RGB").save(path, "JPEG", quality=85)

    return path


profile_index = 0
photos_count = 0

for data in flats:
    photo_id = data["photo"]

    flat = (
        db.query(Flat)
        .filter(Flat.owner_id == owner.id, Flat.address == data["address"])
        .first()
    )

    if not flat:
        flat_data = data.copy()
        del flat_data["photo"]

        flat = Flat(**flat_data, owner_id=owner.id, city="Москва", status="verified")

        db.add(flat)
        db.flush()

    if data["shared_rent"]:
        existing_profile = (
            db.query(FlatProfile).filter(FlatProfile.flat_id == flat.id).first()
        )

        schedule, smoking, pets, cleanliness, guests, noise = profiles[profile_index]

        if not existing_profile:
            profile = FlatProfile(
                flat_id=flat.id,
                sleep_schedule=schedule,
                smoking=smoking,
                pets=pets,
                cleanliness=cleanliness,
                guests=guests,
                noise=noise,
            )

            db.add(profile)

        profile_index += 1

    try:
        path = download_photo(photo_id)

        file_key = f"demo/{photo_id}.jpg"

        s3.upload_file(
            str(path), PHOTOS_BUCKET, file_key, ExtraArgs={"ContentType": "image/jpeg"}
        )

        existing_photo = (
            db.query(FlatPhoto)
            .filter(FlatPhoto.flat_id == flat.id, FlatPhoto.file_key == file_key)
            .first()
        )

        if not existing_photo:
            photo = FlatPhoto(flat_id=flat.id, file_key=file_key)

            db.add(photo)

        photos_count += 1

        print(f"Готово: {flat.title}")

    except Exception as error:
        print(f"Ошибка фотографии: {flat.title} — {error}")

    db.commit()


print()
print("Наполнение базы завершено")
print("Обработано квартир:", len(flats))
print("Загружено фотографий:", photos_count)

db.close()
