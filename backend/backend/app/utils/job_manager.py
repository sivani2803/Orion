"""Thread-pooled background job execution and status tracking."""

from __future__ import annotations

import threading
import uuid
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import Any, Callable


@dataclass
class JobRecord:
    """Represents the state of an asynchronous analytical or ML background job."""

    job_id: str
    user_id: int
    job_type: str
    status: str = "pending"  # pending | running | completed | failed
    created_at: str = field(default_factory=lambda: datetime.now(timezone.utc).isoformat())
    started_at: str | None = None
    completed_at: str | None = None
    result: Any = None
    error: str | None = None


class JobManager:
    """Thread-safe background job executor scoped by user ownership."""

    def __init__(self, max_workers: int = 4) -> None:
        self._executor = ThreadPoolExecutor(max_workers=max_workers, thread_name_prefix="orion-job")
        self._jobs: dict[str, JobRecord] = {}
        self._lock = threading.Lock()

    def submit(
        self,
        user_id: int,
        job_type: str,
        fn: Callable[..., Any],
        *args: Any,
        **kwargs: Any,
    ) -> JobRecord:
        job_id = uuid.uuid4().hex
        record = JobRecord(job_id=job_id, user_id=user_id, job_type=job_type)
        with self._lock:
            self._jobs[job_id] = record

        def _runner() -> None:
            with self._lock:
                record.status = "running"
                record.started_at = datetime.now(timezone.utc).isoformat()
            try:
                output = fn(*args, **kwargs)
                with self._lock:
                    record.status = "completed"
                    record.result = output
                    record.completed_at = datetime.now(timezone.utc).isoformat()
            except Exception as exc:  # pragma: no cover - captured into job status
                with self._lock:
                    record.status = "failed"
                    record.error = str(exc)
                    record.completed_at = datetime.now(timezone.utc).isoformat()

        self._executor.submit(_runner)
        return record

    def get(self, job_id: str, user_id: int) -> JobRecord | None:
        with self._lock:
            record = self._jobs.get(job_id)
            if record is None or record.user_id != user_id:
                return None
            return record

    def list_for_user(self, user_id: int, limit: int = 50) -> list[JobRecord]:
        with self._lock:
            items = [r for r in self._jobs.values() if r.user_id == user_id]
        items.sort(key=lambda r: r.created_at, reverse=True)
        return items[:limit]


job_manager = JobManager()
