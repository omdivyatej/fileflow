import boto3
import json

sqs = boto3.client("sqs", region_name="ap-south-1")

queue_url = "https://sqs.ap-south-1.amazonaws.com/945697023314/fileflow-jobs"

#meaning of enque_job: enqueue a job to the queue
def enqueue_job(job_id: str, key: str, original_filename: str):
    message = {
        "job_id": job_id,
        "key": key,
        "original_filename": original_filename,
    }
    sqs.send_message(
        QueueUrl=queue_url,
        MessageBody=json.dumps(message),
    )
