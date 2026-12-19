"""Typed errors raised by the protocol gateway."""

from __future__ import annotations


class ProtocolGatewayError(Exception):
    """Base error for gateway failures."""


class ProtocolError(ProtocolGatewayError):
    """Wire-protocol encode, decode, or transaction failure."""


class ProtocolTimeoutError(ProtocolError):
    """A protocol transaction exceeded its deadline."""


class ValidationError(ProtocolGatewayError):
    """Payload, register, or event failed structural validation."""


class SafetyError(ProtocolGatewayError):
    """A command violated a hard safety interlock."""


class DeviceUnavailableError(ProtocolGatewayError):
    """The target device is offline, quarantined, or in failover."""


class FailoverActiveError(DeviceUnavailableError):
    """Supervisory writes are blocked while the edge is in failover."""
