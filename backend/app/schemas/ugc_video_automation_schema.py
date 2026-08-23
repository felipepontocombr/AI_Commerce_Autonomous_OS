from typing import Any, Literal

from pydantic import BaseModel, Field


class UGCVideoAutomationRequest(BaseModel):
    produto: str = Field(min_length=1)
    dor: str = Field(min_length=1)
    beneficios: list[str] = Field(min_length=1, max_length=8)
    publico: str = Field(min_length=1)


class UGCVideoAutomationJobResponse(BaseModel):
    job_id: str
    status: str
    status_url: str


class UGCVideoAutomationStatusResponse(BaseModel):
    job_id: str
    status: Literal["queued", "started", "finished", "failed", "deferred", "scheduled", "stopped", "canceled", "unknown"] | str
    result: dict[str, Any] | None = None
    error: str | None = None
