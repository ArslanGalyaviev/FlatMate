import os
from pathlib import Path
from uuid import uuid4

import boto3
from dotenv import load_dotenv

load_dotenv()

PHOTOS_BUCKET = os.environ["S3_PHOTOS_BUCKET"]
DOCUMENTS_BUCKET = os.environ["S3_DOCUMENTS_BUCKET"]

BACKUP_DIR = Path(__file__).resolve().parent.parent / "storage_backup"

s3 = boto3.client(
    "s3",
    endpoint_url=os.environ["S3_ENDPOINT"],
    aws_access_key_id=os.environ["MINIO_ROOT_USER"],
    aws_secret_access_key=os.environ["MINIO_ROOT_PASSWORD"],
    region_name="us-east-1",
)


def create_buckets():
    response = s3.list_buckets()
    existing_buckets = [bucket["Name"] for bucket in response["Buckets"]]

    for bucket in [PHOTOS_BUCKET, DOCUMENTS_BUCKET]:
        if bucket not in existing_buckets:
            s3.create_bucket(Bucket=bucket)

        folder = BACKUP_DIR / bucket
        folder.mkdir(parents=True, exist_ok=True)

    restore_files()


def restore_files():
    for bucket in [PHOTOS_BUCKET, DOCUMENTS_BUCKET]:
        folder = BACKUP_DIR / bucket

        existing_files = set()

        paginator = s3.get_paginator("list_objects_v2")

        for page in paginator.paginate(Bucket=bucket):
            for item in page.get("Contents", []):
                existing_files.add(item["Key"])

        count = 0

        for path in folder.rglob("*"):
            if not path.is_file() or path.is_symlink():
                continue

            file_key = path.relative_to(folder).as_posix()

            if file_key not in existing_files:
                s3.upload_file(str(path), bucket, file_key)
                count += 1

        print(f"{bucket}: восстановлено файлов — {count}")


def upload_file(file, bucket: str, extension: str):
    file_key = f"{uuid4()}.{extension}"

    path = BACKUP_DIR / bucket / file_key
    path.parent.mkdir(parents=True, exist_ok=True)

    content = file.read()
    path.write_bytes(content)

    s3.upload_file(str(path), bucket, file_key)

    return file_key


def delete_file(bucket: str, file_key: str):
    path = BACKUP_DIR / bucket / file_key

    if not path.resolve().is_relative_to((BACKUP_DIR / bucket).resolve()):
        raise ValueError("Некорректный путь к файлу")

    s3.delete_object(Bucket=bucket, Key=file_key)

    if path.exists():
        path.unlink()


def get_file_url(bucket: str, file_key: str):
    return s3.generate_presigned_url(
        "get_object", Params={"Bucket": bucket, "Key": file_key}, ExpiresIn=300
    )
