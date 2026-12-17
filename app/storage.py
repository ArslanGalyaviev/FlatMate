import os
from uuid import uuid4

import boto3
from dotenv import load_dotenv

load_dotenv()

PHOTOS_BUCKET = os.environ["S3_PHOTOS_BUCKET"]
DOCUMENTS_BUCKET = os.environ["S3_DOCUMENTS_BUCKET"]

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


def upload_file(file, bucket: str, extension: str):
    file_key = f"{uuid4()}.{extension}"

    s3.upload_fileobj(file, bucket, file_key)

    return file_key


def delete_file(bucket: str, file_key: str):
    s3.delete_object(Bucket=bucket, Key=file_key)


def get_file_url(bucket: str, file_key: str):
    return s3.generate_presigned_url(
        "get_object", Params={"Bucket": bucket, "Key": file_key}, ExpiresIn=300
    )
