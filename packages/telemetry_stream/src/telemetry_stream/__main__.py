"""CLI entrypoint: python -m telemetry_stream."""

from __future__ import annotations

import uvicorn

from telemetry_stream.config import Settings


def main() -> None:
    settings = Settings()
    uvicorn.run(
        "telemetry_stream.server:app",
        host=settings.host,
        port=settings.port,
        factory=False,
        log_level="info",
    )


if __name__ == "__main__":
    main()
