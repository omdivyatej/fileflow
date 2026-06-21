import os
import aiofiles

UPLOAD_DIR = "uploads"


async def save_file(job_id: str, filename: str, content: bytes) -> str:
    # store under job_id to avoid filename collisions
    # two users uploading "data.csv" must not overwrite each other
    path = os.path.join(UPLOAD_DIR, f"{job_id}_{filename}")
    async with aiofiles.open(path, "wb") as f:
        await f.write(content)
    return path