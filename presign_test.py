import boto3
from botocore.config import Config

s3 = boto3.client(
    "s3",
    region_name="ap-south-1",
    config=Config(signature_version="s3v4"),
)

url = s3.generate_presigned_url(
    ClientMethod="put_object",
    Params={
        "Bucket": "fileflow-uploads-om-4823",
        "Key": "test/test.txt",
    },
    ExpiresIn=300,
)
print(url)