from io import BytesIO

from app import storage


def test_create_buckets(test_storage):
    response = test_storage.list_buckets()

    names = [bucket["Name"] for bucket in response["Buckets"]]

    assert storage.PHOTOS_BUCKET in names
    assert storage.DOCUMENTS_BUCKET in names


def test_upload_file(test_storage):
    file = BytesIO(b"test data")

    key = storage.upload_file(file, storage.PHOTOS_BUCKET, "jpg")

    response = test_storage.get_object(Bucket=storage.PHOTOS_BUCKET, Key=key)

    assert response["Body"].read() == b"test data"


def test_delete_file(test_storage):
    file = BytesIO(b"test data")

    key = storage.upload_file(file, storage.PHOTOS_BUCKET, "jpg")

    storage.delete_file(storage.PHOTOS_BUCKET, key)

    response = test_storage.list_objects_v2(Bucket=storage.PHOTOS_BUCKET)

    assert response["KeyCount"] == 0

    path = storage.BACKUP_DIR / storage.PHOTOS_BUCKET / key

    assert not path.exists()


def test_restore_files(test_storage):
    file = BytesIO(b"backup test")

    key = storage.upload_file(file, storage.PHOTOS_BUCKET, "jpg")

    test_storage.delete_object(Bucket=storage.PHOTOS_BUCKET, Key=key)

    storage.restore_files()

    response = test_storage.get_object(Bucket=storage.PHOTOS_BUCKET, Key=key)

    assert response["Body"].read() == b"backup test"


def test_generate_url(test_storage):
    url = storage.get_file_url(storage.DOCUMENTS_BUCKET, "passport.pdf")

    assert "passport.pdf" in url
