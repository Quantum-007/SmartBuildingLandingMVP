"""Injectable clocks so HIL runs and tests stay deterministic."""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime, timedelta, timezone
from typing import Protocol


class Clock(Protocol):
    def now(self) -> datetime:
        """Return the current timezone-aware UTC timestamp."""

    def monotonic(self) -> float:
        """Return a monotonic second counter."""

    def sleep(self, seconds: float) -> None:
        """Advance or wait for ``seconds``."""


class SystemClock:
    """Wall-clock implementation used on a live edge node."""

    def now(self) -> datetime:
        return datetime.now(timezone.utc)

    def monotonic(self) -> float:
        import time

        return time.monotonic()

    def sleep(self, seconds: float) -> None:
        import time

        if seconds > 0:
            time.sleep(seconds)


@dataclass
class FakeClock:
    """Manually advanced clock for deterministic HIL and unit tests."""

    instant: datetime = field(
        default_factory=lambda: datetime(2026, 7, 15, 16, 0, tzinfo=timezone.utc)
    )
    mono: float = 0.0

    def now(self) -> datetime:
        return self.instant

    def monotonic(self) -> float:
        return self.mono

    def sleep(self, seconds: float) -> None:
        self.advance(seconds)

    def advance(self, seconds: float) -> None:
        if seconds < 0:
            raise ValueError("FakeClock cannot move backwards")
        self.mono += seconds
        self.instant = self.instant + timedelta(seconds=seconds)
