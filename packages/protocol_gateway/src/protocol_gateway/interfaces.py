"""Protocol adapter contracts shared by every field and grid client."""

from __future__ import annotations

from abc import ABC, abstractmethod
from typing import Iterable, Sequence

from protocol_gateway.types import ProtocolKind, TelemetryPoint, WriteResult


class ProtocolAdapter(ABC):
    """Synchronous adapter used by the edge gateway."""

    kind: ProtocolKind

    @abstractmethod
    def connect(self) -> None:
        """Open sockets or HTTP sessions."""

    @abstractmethod
    def close(self) -> None:
        """Release sockets and subscriptions."""

    @abstractmethod
    def heartbeat(self) -> bool:
        """Return True when the remote endpoint is reachable."""

    @abstractmethod
    def read(self, point_id: str) -> TelemetryPoint:
        """Read one engineering point."""

    @abstractmethod
    def write(self, point_id: str, value: float, **kwargs: object) -> WriteResult:
        """Write one engineering point after safety clamping."""

    def read_many(self, point_ids: Sequence[str]) -> list[TelemetryPoint]:
        return [self.read(point_id) for point_id in point_ids]

    def write_many(self, items: Iterable[tuple[str, float]]) -> list[WriteResult]:
        return [self.write(point_id, value) for point_id, value in items]
