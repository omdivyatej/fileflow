from pydantic import BaseModel
from enum import Enum
from datetime import datetime
from typing import Optional


class JobStatus(str, Enum):
    PENDING = "pending"        # job created, file not uploaded yet
    QUEUED = "queued"          # upload confirmed, pushed to SQS
    PROCESSING = "processing"  # worker picked it up
    COMPLETED = "completed"    # done
    FAILED = "failed"          # something broke


class Job(BaseModel):
    job_id: str
    user_id: str
    filename: str
    status: JobStatus
    created_at: datetime
    key: Optional[str] = None
    result_url: Optional[str] = None
    error: Optional[str] = None