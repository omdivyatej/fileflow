import redis
import json
import uuid
from datetime import datetime, timezone
from app.models import Job, JobStatus

# Redis connection - job status lives here, NOT in server memory
# Remember why? Stateless servers. Any server can look up any job.
r = redis.Redis(host="localhost", port=6379, decode_responses=True)

JOB_TTL = 60 * 60 * 24  # jobs expire after 24h


def create_job(user_id: str, filename: str) -> Job:
    job = Job(
        job_id=str(uuid.uuid4()),
        user_id=user_id,
        filename=filename,
        status=JobStatus.PENDING,
        created_at=datetime.now(timezone.utc),
    )
    _save(job)
    return job


def get_job(job_id: str) -> Job | None:
    data = r.get(f"job:{job_id}")
    if not data:
        return None
    return Job(**json.loads(data))


def update_job(job_id: str, **fields) -> Job | None:
    job = get_job(job_id)
    if not job:
        return None
    for key, value in fields.items():
        setattr(job, key, value)
    _save(job)
    return job



def _save(job: Job):
    # store with TTL so dead jobs auto-expire (remember TTL discussion?)
    r.setex(
        f"job:{job.job_id}",
        JOB_TTL,
        job.model_dump_json(),
    )