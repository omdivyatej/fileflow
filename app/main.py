import os
from fastapi import FastAPI, Form, HTTPException
from fastapi.responses import FileResponse
from app.jobs import create_job, get_job, update_job
from app.s3_client import generate_upload_url, file_exists
from app.sqs_client import enqueue_job
from app.models import JobStatus
app = FastAPI(title="FileFlow")

STATIC_DIR = os.path.join(os.path.dirname(__file__), "static")


@app.get("/")
def index():
    # tiny test UI so you don't have to curl
    return FileResponse(os.path.join(STATIC_DIR, "index.html"))


@app.get("/health")
def health():
    # load balancers ping this to know if server is alive
    return {"status": "ok"}

@app.post("/upload")
def request_upload(user_id: str = Form(...), filename: str = Form(...)):
    job = create_job(user_id=user_id, filename=filename)
    presigned = generate_upload_url(job.job_id, filename)
    # persist the key so /complete doesn't have to trust the client
    update_job(job.job_id, key=presigned["key"])
    return {
        "job_id": job.job_id,
        "upload_url": presigned["upload_url"],
        "key": presigned["key"],
        "status": job.status,
    }


@app.post("/uploads/{job_id}/complete")
def confirm_upload(job_id: str):
    # user calls this AFTER successfully uploading to S3
    job = get_job(job_id)
    if not job:
        raise HTTPException(404, "Job not found")

    # idempotency: only enqueue on the first confirm
    if job.status != JobStatus.PENDING:
        return {"job_id": job_id, "status": job.status}

    if not job.key:
        raise HTTPException(400, "Job has no upload key")

    # verify the file actually landed before enqueueing - don't trust the caller
    if not file_exists(job.key):
        raise HTTPException(400, "File not found in storage")

    enqueue_job(job_id, job.key, job.filename)
    updated = update_job(job_id, status=JobStatus.QUEUED)
    return {"job_id": job_id, "status": updated.status if updated else JobStatus.QUEUED}

@app.get("/jobs/{job_id}")
def job_status(job_id: str):
    job = get_job(job_id)
    if not job:
        raise HTTPException(status_code=404, detail="Job not found")
    return job