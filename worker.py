import boto3
import json
import time
from app.jobs import update_job
from app.models import JobStatus

sqs = boto3.client("sqs", region_name="ap-south-1")
s3 = boto3.client("s3", region_name="ap-south-1")

QUEUE_URL = "https://sqs.ap-south-1.amazonaws.com/945697023314/fileflow-jobs"
BUCKET = "fileflow-uploads-om-4823"


def process_file(job_id: str, key: str, filename: str):
    """The actual work. For now, just read the file and count bytes.
    Later: resize images, parse CSVs, whatever."""
    print(f"[worker] processing {key}")

    # mark as processing
    update_job(job_id, status=JobStatus.PROCESSING)

    # download from S3 to process
    response = s3.get_object(Bucket=BUCKET, Key=key)
    content = response["Body"].read()

    # ---- the "processing" ---- (placeholder work)
    size = len(content)
    line_count = content.count(b"\n")
    time.sleep(2)  # simulate slow work so you can watch it

    print(f"[worker] done. size={size} bytes, lines={line_count}")

    # mark complete
    update_job(job_id, status=JobStatus.COMPLETED, result_url=f"processed/{key}")


def poll():
    print("[worker] started, polling SQS...")
    while True:
        #sqs receive message is used to pull a new message from the queue
        # long polling: wait up to 20s for a message (efficient, fewer empty calls)
        resp = sqs.receive_message(
            QueueUrl=QUEUE_URL,
            MaxNumberOfMessages=1,
            WaitTimeSeconds=20,       # long poll - key efficiency setting
            VisibilityTimeout=30,     # hide message for 30s while we work
        )

        messages = resp.get("Messages", [])
        if not messages:
            continue  # no messages, poll again

        for msg in messages:
            body = json.loads(msg["Body"])
            receipt = msg["ReceiptHandle"]  # needed to delete

            try:
                process_file(
                    body["job_id"],
                    body["key"],
                    body["original_filename"],
                )
                # SUCCESS - now delete so it doesn't reappear
                sqs.delete_message(QueueUrl=QUEUE_URL, ReceiptHandle=receipt)
                print("[worker] message deleted")

            except Exception as e:
                # record the failure in Redis so the status isn't stuck at PROCESSING
                update_job(body["job_id"], status=JobStatus.FAILED, error=str(e))
                # DON'T delete - message will reappear after visibility timeout
                # and be retried automatically. This is the crash-safety.
                print(f"[worker] FAILED: {e}. Message will retry.")


if __name__ == "__main__":
    poll()