from datetime import datetime
from typing import Any
from typing import Literal

from pydantic import BaseModel
from pydantic import Field


class PerformanceIngestionEventCreate(BaseModel):
    external_event_id: str = Field(min_length=1, max_length=256)
    source: str = Field(default="marketplace_api", min_length=1, max_length=128)
    source_account: str | None = Field(default=None, max_length=256)
    marketplace: str = Field(min_length=1, max_length=128)
    metric_mode: Literal["incremental", "cumulative"] = "incremental"

    sku: str = Field(min_length=1, max_length=256)
    workflow_run_id: str | None = Field(default=None, max_length=256)
    publication_queue_id: int | None = Field(default=None, ge=1)
    publication_execution_id: int | None = Field(default=None, ge=1)
    product_version: int | None = Field(default=None, ge=1)

    creative_type: str | None = Field(default=None, max_length=256)
    hook: str | None = Field(default=None, max_length=4000)

    views: int = Field(default=0, ge=0)
    clicks: int = Field(default=0, ge=0)
    sales: int = Field(default=0, ge=0)

    snapshot_version: int | None = Field(default=None, ge=1)
    collection_window_start: datetime | None = None
    collection_window_end: datetime | None = None
    event_occurred_at: datetime | None = None
    metadata: dict[str, Any] = Field(default_factory=dict)


class PerformanceIngestionBatchCreate(BaseModel):
    # Raw dictionaries are intentional: one malformed item must be audited as
    # REJECTED instead of making FastAPI reject the entire batch.
    events: list[dict[str, Any]] = Field(min_length=1, max_length=500)


class MockPerformanceCollectorRequest(BaseModel):
    sku: str = Field(min_length=1, max_length=256)
    marketplace: str = Field(min_length=1, max_length=128)
    views: int = Field(default=0, ge=0)
    clicks: int = Field(default=0, ge=0)
    sales: int = Field(default=0, ge=0)

    metric_mode: Literal["incremental", "cumulative"] = "cumulative"
    snapshot_version: int = Field(default=1, ge=1)
    external_event_id: str | None = Field(default=None, max_length=256)
    source_account: str | None = Field(default="mock-account", max_length=256)

    workflow_run_id: str | None = Field(default=None, max_length=256)
    publication_queue_id: int | None = Field(default=None, ge=1)
    publication_execution_id: int | None = Field(default=None, ge=1)
    product_version: int | None = Field(default=None, ge=1)
    creative_type: str | None = Field(default=None, max_length=256)
    hook: str | None = Field(default=None, max_length=4000)

    collection_window_start: datetime | None = None
    collection_window_end: datetime | None = None
    event_occurred_at: datetime | None = None
    metadata: dict[str, Any] = Field(default_factory=dict)
