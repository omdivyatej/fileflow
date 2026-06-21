import boto3
from botocore.config import Config
from botocore.exceptions import ClientError

BUCKET = "fileflow-uploads-om-4823"  # your bucket name

s3 = boto3.client(
    "s3",
    region_name="ap-south-1",  # Mumbai, closest to you
    config=Config(signature_version="s3v4"),  # required for presigned URLs
)

PRESIGN_EXPIRY = 300  # URL valid for 5 minutes


import uuid
from pathlib import Path

def generate_upload_url(job_id: str, filename: str):
    # extract just the extension safely
    ext = Path(filename).suffix  # ".csv" from "data.csv"

    # generate a clean unique key - don't trust user's filename in the path
    file_id = str(uuid.uuid4())
    key = f"uploads/{job_id}/{file_id}{ext}"
    # uploads/abc-123/9f8e7d6c-....csv

    url = s3.generate_presigned_url(
        ClientMethod="put_object",
        Params={"Bucket": BUCKET, "Key": key},
        ExpiresIn=300,
    )

    # remember the ORIGINAL name in your DB/Redis, mapped to this key
    return {
        "upload_url": url,
        "key": key,
        "original_filename": filename,  # store this in job metadata
    }


def file_exists(key: str) -> bool:
    # cheap metadata-only check that the object actually landed in S3
    try:
        s3.head_object(Bucket=BUCKET, Key=key)
        return True
    except ClientError:
        return False


def generate_download_url(key: str) -> str:
    # same idea but for reading a processed file back
    return s3.generate_presigned_url(
        ClientMethod="get_object",
        Params={"Bucket": BUCKET, "Key": key},
        ExpiresIn=PRESIGN_EXPIRY,
    )