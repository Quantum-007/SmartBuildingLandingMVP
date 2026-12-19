"""Runtime configuration for the telemetry streamer."""

from __future__ import annotations

from typing import Literal

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_prefix="TELEMETRY_",
        env_file=".env",
        extra="ignore",
    )

    host: str = "0.0.0.0"
    port: int = 8080
    ring_buffer_size: int = Field(default=100_000, ge=16)
    subscriber_queue_size: int = Field(default=1024, ge=1)
    backpressure_policy: Literal["drop_oldest", "drop_newest", "disconnect"] = "drop_oldest"
    slow_consumer_drop_limit: int = Field(default=10_000, ge=1)
    ingest_batch_limit: int = Field(default=1000, ge=1)
    persist_batch_size: int = Field(default=200, ge=1)
    persist_flush_ms: int = Field(default=50, ge=1)
    sse_heartbeat_seconds: float = Field(default=15.0, gt=0)
    database_url: str | None = None
    redis_url: str | None = None
    redis_channel: str = "telemetry.events"
    instance_id: str | None = None
