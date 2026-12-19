"""Prometheus metrics for ingest, fan-out, replay, and backpressure."""

from __future__ import annotations

from prometheus_client import CollectorRegistry, Counter, Gauge, Histogram, generate_latest


class StreamMetrics:
    def __init__(self, registry: CollectorRegistry | None = None) -> None:
        self.registry = registry or CollectorRegistry()
        self.ingest_total = Counter(
            "telemetry_ingest_total",
            "Telemetry frames accepted by the ingest path.",
            ["frame_type"],
            registry=self.registry,
        )
        self.ingest_rejected_total = Counter(
            "telemetry_ingest_rejected_total",
            "Telemetry frames rejected by schema validation or batch limits.",
            ["reason"],
            registry=self.registry,
        )
        self.fanout_total = Counter(
            "telemetry_fanout_total",
            "Events delivered into subscriber queues.",
            registry=self.registry,
        )
        self.dropped_total = Counter(
            "telemetry_dropped_total",
            "Events dropped because a subscriber queue was full.",
            ["policy"],
            registry=self.registry,
        )
        self.disconnect_total = Counter(
            "telemetry_slow_consumer_disconnect_total",
            "Subscribers disconnected after exceeding the drop limit.",
            registry=self.registry,
        )
        self.replay_total = Counter(
            "telemetry_replay_total",
            "Events replayed from the ring buffer.",
            registry=self.registry,
        )
        self.replay_gap_total = Counter(
            "telemetry_replay_gap_total",
            "Reconnects whose requested sequence had already left the ring buffer.",
            registry=self.registry,
        )
        self.subscribers = Gauge(
            "telemetry_subscribers",
            "Currently connected streaming subscribers.",
            ["transport"],
            registry=self.registry,
        )
        self.ring_buffer_occupancy = Gauge(
            "telemetry_ring_buffer_occupancy",
            "Events currently retained in the replay ring buffer.",
            registry=self.registry,
        )
        self.ingest_latency = Histogram(
            "telemetry_ingest_latency_seconds",
            "End-to-end ingest latency from accept to fan-out.",
            buckets=(
                0.0001,
                0.00025,
                0.0005,
                0.001,
                0.0025,
                0.005,
                0.01,
                0.025,
                0.05,
                0.1,
                0.25,
                0.5,
                1.0,
            ),
            registry=self.registry,
        )
        self.persist_total = Counter(
            "telemetry_persist_total",
            "Frames written to TimescaleDB.",
            ["frame_type"],
            registry=self.registry,
        )
        self.persist_errors_total = Counter(
            "telemetry_persist_errors_total",
            "TimescaleDB persist failures.",
            registry=self.registry,
        )

    def render(self) -> bytes:
        return generate_latest(self.registry)
