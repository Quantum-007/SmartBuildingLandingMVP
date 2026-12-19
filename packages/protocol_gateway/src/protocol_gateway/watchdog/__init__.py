"""Edge watchdog, telemetry quarantine, and sensor anomaly detection."""

from protocol_gateway.watchdog.anomaly import Anomaly, AnomalyDetector, AnomalyKind
from protocol_gateway.watchdog.failover import EdgeWatchdog, FailoverState, WatchdogSnapshot

__all__ = [
    "Anomaly",
    "AnomalyDetector",
    "AnomalyKind",
    "EdgeWatchdog",
    "FailoverState",
    "WatchdogSnapshot",
]
