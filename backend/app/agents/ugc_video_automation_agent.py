from __future__ import annotations

from app.services.ugc_video_queue_service import UGCVideoQueueService


class UGCVideoAutomationAgent:
    """Queues the fully automated 64-second UGC video production pipeline."""

    NAME = "VideoSell AI Automation"
    ROLE = "UGC Video Automation AI"
    DEPARTMENT = "Creative"
    OBJECTIVE = (
        "Gerar roteiro, oito cenas UGC, narração, render final e upload S3 "
        "por APIs, sem copiar e colar"
    )

    def __init__(self, queue_service: UGCVideoQueueService | None = None):
        self.queue_service = queue_service or UGCVideoQueueService()

    def profile(self) -> dict:
        return {
            "name": self.NAME,
            "role": self.ROLE,
            "department": self.DEPARTMENT,
            "objective": self.OBJECTIVE,
            "status": "active",
        }

    def enqueue(self, *, produto: str, dor: str, beneficios: list[str], publico: str) -> dict:
        payload = {
            "produto": produto.strip(),
            "dor": dor.strip(),
            "beneficios": [item.strip() for item in beneficios if item.strip()],
            "publico": publico.strip(),
        }
        return self.queue_service.enqueue(payload)

    def status(self, job_id: str) -> dict:
        return self.queue_service.status(job_id)
