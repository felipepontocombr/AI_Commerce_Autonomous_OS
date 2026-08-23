from __future__ import annotations

import os


class UGCVideoQueueDisabled(RuntimeError):
    pass


class UGCVideoQueueService:
    """Small RQ adapter. Imports RQ/Redis lazily so read-only app code stays importable."""

    def __init__(self, redis_url: str | None = None, queue_name: str | None = None):
        self.redis_url = redis_url or os.getenv("REDIS_URL", "redis://redis:6379/0")
        self.queue_name = queue_name or os.getenv("UGC_VIDEO_QUEUE", "ugc-video")

    @staticmethod
    def enabled() -> bool:
        return os.getenv("UGC_VIDEO_AUTOMATION_ENABLED", "false").strip().lower() in {
            "1",
            "true",
            "yes",
            "on",
        }

    def enqueue(self, payload: dict) -> dict:
        if not self.enabled():
            raise UGCVideoQueueDisabled(
                "UGC video automation is disabled. Set UGC_VIDEO_AUTOMATION_ENABLED=true only after homologation."
            )

        from redis import Redis
        from rq import Queue

        connection = Redis.from_url(self.redis_url)
        queue = Queue(self.queue_name, connection=connection)
        timeout = int(os.getenv("UGC_VIDEO_JOB_TIMEOUT_SECONDS", "7200"))
        job = queue.enqueue(
            "app.services.ugc_video_automation_service.executar_job_ugc_video",
            payload,
            job_timeout=timeout,
            result_ttl=int(os.getenv("UGC_VIDEO_RESULT_TTL_SECONDS", "86400")),
            failure_ttl=int(os.getenv("UGC_VIDEO_FAILURE_TTL_SECONDS", "604800")),
        )
        return {
            "job_id": job.id,
            "status": "queued",
            "status_url": f"/agents/ugc-video/auto/jobs/{job.id}",
        }

    def status(self, job_id: str) -> dict:
        from redis import Redis
        from rq.job import Job
        from rq.exceptions import NoSuchJobError

        connection = Redis.from_url(self.redis_url)
        try:
            job = Job.fetch(job_id, connection=connection)
        except NoSuchJobError:
            return {"job_id": job_id, "status": "unknown", "result": None, "error": None}

        status = str(job.get_status(refresh=True))
        error = "UGC_VIDEO_JOB_FAILED" if status == "failed" else None
        result = job.result if status == "finished" else None
        return {"job_id": job.id, "status": status, "result": result, "error": error}
