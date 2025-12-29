"""In-memory storage for job data."""
import uuid
from dataclasses import dataclass, field
from typing import Optional
from datetime import datetime


@dataclass
class JobData:
    """Data stored for a tailoring job."""
    job_id: str
    original_tex: str
    tailored_tex: str
    pdf_path: Optional[str] = None
    tex_path: Optional[str] = None
    work_dir: Optional[str] = None
    created_at: datetime = field(default_factory=datetime.now)
    

class JobStorage:
    """In-memory storage for tailoring jobs."""
    
    def __init__(self):
        self._jobs: dict[str, JobData] = {}
    
    def create_job(self, original_tex: str) -> str:
        """Create a new job and return its ID."""
        job_id = str(uuid.uuid4())[:8]
        self._jobs[job_id] = JobData(
            job_id=job_id,
            original_tex=original_tex,
            tailored_tex=original_tex
        )
        return job_id
    
    def get_job(self, job_id: str) -> Optional[JobData]:
        """Get job data by ID."""
        return self._jobs.get(job_id)
    
    def update_job(self, job_id: str, **kwargs) -> bool:
        """Update job data."""
        job = self._jobs.get(job_id)
        if not job:
            return False
        for key, value in kwargs.items():
            if hasattr(job, key):
                setattr(job, key, value)
        return True
    
    def delete_job(self, job_id: str) -> bool:
        """Delete a job."""
        if job_id in self._jobs:
            del self._jobs[job_id]
            return True
        return False
    
    def cleanup_old_jobs(self, max_age_hours: int = 1):
        """Remove jobs older than max_age_hours."""
        now = datetime.now()
        to_delete = []
        for job_id, job in self._jobs.items():
            age = (now - job.created_at).total_seconds() / 3600
            if age > max_age_hours:
                to_delete.append(job_id)
        for job_id in to_delete:
            self.delete_job(job_id)


# Singleton instance
_storage = None

def get_storage() -> JobStorage:
    """Get or create the storage singleton."""
    global _storage
    if _storage is None:
        _storage = JobStorage()
    return _storage
