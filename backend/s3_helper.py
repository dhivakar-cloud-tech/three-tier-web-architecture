import os
import boto3
from botocore.exceptions import BotoCoreError, ClientError

S3_BUCKET_NAME = os.getenv("S3_BUCKET_NAME", "").strip()
AWS_REGION = os.getenv("AWS_REGION", "ap-south-1")
PRESIGNED_EXPIRY_SECONDS = int(os.getenv("PRESIGNED_EXPIRY_SECONDS", "900"))  # 15 minutes

_s3_client = None


def _get_s3_client():
    global _s3_client
    if _s3_client is None:
        _s3_client = boto3.client("s3", region_name=AWS_REGION)
    return _s3_client


def get_image_url(image_key: str) -> dict:
    """Return a 15-min S3 Pre-Signed URL when S3_BUCKET_NAME is configured,
    or a local static fallback URL when running locally on a laptop."""
    if not S3_BUCKET_NAME:
        filename = os.path.basename(image_key)
        return {
            "url": f"/local-images/{filename}",
            "source": "Local Fallback (set S3_BUCKET_NAME on AWS)",
        }

    try:
        client = _get_s3_client()
        signed_url = client.generate_presigned_url(
            ClientMethod="get_object",
            Params={"Bucket": S3_BUCKET_NAME, "Key": image_key},
            ExpiresIn=PRESIGNED_EXPIRY_SECONDS,
        )
        return {
            "url": signed_url,
            "source": f"Private S3 Pre-Signed URL ({PRESIGNED_EXPIRY_SECONDS // 60}-min expiry)",
        }
    except (BotoCoreError, ClientError) as exc:
        filename = os.path.basename(image_key)
        return {
            "url": f"/local-images/{filename}",
            "source": f"Fallback (S3 signing error: {type(exc).__name__})",
        }
