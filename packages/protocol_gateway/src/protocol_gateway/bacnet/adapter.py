"""BACnet/IP client adapter with COV, priority writes, and safety clamping."""

from __future__ import annotations

import socket
from dataclasses import dataclass, field

from protocol_gateway.bacnet.codec import (
    PDU_COMPLEX_ACK,
    PDU_ERROR,
    PDU_SIMPLE_ACK,
    PDU_UNCONFIRMED,
    SVC_I_AM,
    SVC_READ_PROPERTY,
    SVC_SUBSCRIBE_COV,
    SVC_UNCONFIRMED_COV,
    SVC_WHO_IS,
    SVC_WRITE_PROPERTY,
    decode_apdu,
    decode_bvlc_npdu,
    encode_bvlc_npdu,
    encode_confirmed_request,
    encode_null,
    encode_read_property,
    encode_real,
    encode_subscribe_cov,
    encode_unconfirmed,
    encode_who_is,
    encode_write_property,
    parse_cov_notification,
    parse_read_property_ack,
)
from protocol_gateway.bacnet.objects import PROP_PRESENT_VALUE, BacnetObjectStore
from protocol_gateway.clock import Clock, SystemClock
from protocol_gateway.exceptions import ProtocolError, ProtocolTimeoutError, ValidationError
from protocol_gateway.interfaces import ProtocolAdapter
from protocol_gateway.safety import clamp_named
from protocol_gateway.types import ProtocolKind, Quality, TelemetryPoint, WriteResult


@dataclass
class CovNotice:
    point_id: str
    value: float
    process_id: int


@dataclass
class BacnetIpAdapter(ProtocolAdapter):
    host: str
    port: int
    store: BacnetObjectStore
    timeout_s: float = 1.0
    clock: Clock = field(default_factory=SystemClock)
    kind: ProtocolKind = field(default=ProtocolKind.BACNET_IP, init=False)
    _sock: socket.socket | None = field(default=None, init=False, repr=False)
    _invoke: int = field(default=1, init=False, repr=False)
    _cov: list[CovNotice] = field(default_factory=list, init=False, repr=False)
    _process_id: int = field(default=17, init=False, repr=False)

    def connect(self) -> None:
        sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        sock.bind(("127.0.0.1", 0))
        sock.settimeout(self.timeout_s)
        self._sock = sock

    def close(self) -> None:
        if self._sock is not None:
            self._sock.close()
            self._sock = None

    def heartbeat(self) -> bool:
        try:
            self.who_is()
            return True
        except (ProtocolError, ProtocolTimeoutError, OSError):
            return False

    def who_is(self) -> int:
        sock = self._require_sock()
        apdu = encode_unconfirmed(SVC_WHO_IS, encode_who_is())
        sock.sendto(encode_bvlc_npdu(apdu, broadcast=True, expecting_reply=False), (self.host, self.port))
        frame = self._recv_until(lambda f: f.pdu_type == PDU_UNCONFIRMED and f.service == SVC_I_AM)
        return self.store.device_instance if frame else self.store.device_instance

    def read(self, point_id: str) -> TelemetryPoint:
        binding = self.store.binding(point_id)
        value = self.read_property(binding.object_type, binding.instance, PROP_PRESENT_VALUE)
        return TelemetryPoint(
            point_id=point_id,
            value=float(value),
            unit=binding.unit,
            timestamp=self.clock.now(),
            quality=Quality.GOOD,
            source=self.kind,
            asset_id=point_id.split(".", 1)[0],
        )

    def write(self, point_id: str, value: float, **kwargs: object) -> WriteResult:
        priority = int(kwargs.get("priority", 8))
        if not 1 <= priority <= 16:
            raise ValidationError("BACnet priority must be 1..16")
        applied, clamped = clamp_named(self.store.binding(point_id).clamp_key, float(value))
        binding = self.store.binding(point_id)
        self.write_property(
            binding.object_type,
            binding.instance,
            PROP_PRESENT_VALUE,
            encode_real(applied),
            priority=priority,
        )
        return WriteResult(
            point_id=point_id,
            requested=float(value),
            applied=applied,
            clamped=clamped,
            priority=priority,
            message="clamped to safety envelope" if clamped else "written",
        )

    def release(self, point_id: str, priority: int = 8) -> WriteResult:
        if not 1 <= priority <= 16:
            raise ValidationError("BACnet priority must be 1..16")
        binding = self.store.binding(point_id)
        self.write_property(
            binding.object_type,
            binding.instance,
            PROP_PRESENT_VALUE,
            encode_null(),
            priority=priority,
        )
        current = float(self.read_property(binding.object_type, binding.instance, PROP_PRESENT_VALUE))
        return WriteResult(
            point_id=point_id,
            requested=current,
            applied=current,
            clamped=False,
            released=True,
            priority=priority,
            message="priority relinquished",
        )

    def subscribe_cov(self, point_id: str, lifetime_s: int = 60) -> None:
        binding = self.store.binding(point_id)
        payload = encode_subscribe_cov(
            self._process_id,
            binding.object_type,
            binding.instance,
            confirmed=False,
            lifetime_s=lifetime_s,
        )
        self._transact(SVC_SUBSCRIBE_COV, payload)

    def drain_cov(self, wait_s: float = 0.3) -> list[CovNotice]:
        sock = self._require_sock()
        deadline_sock_timeout = sock.gettimeout()
        sock.settimeout(wait_s)
        try:
            while True:
                try:
                    datagram, _addr = sock.recvfrom(2048)
                except socket.timeout:
                    break
                self._ingest(datagram)
        finally:
            sock.settimeout(deadline_sock_timeout)
        notices = list(self._cov)
        self._cov.clear()
        return notices

    def read_property(self, object_type: int, instance: int, property_id: int) -> object:
        payload = encode_read_property(object_type, instance, property_id)
        frame = self._transact(SVC_READ_PROPERTY, payload)
        if frame.pdu_type != PDU_COMPLEX_ACK:
            raise ProtocolError("ReadProperty did not return Complex-ACK")
        return parse_read_property_ack(frame.payload)

    def write_property(
        self,
        object_type: int,
        instance: int,
        property_id: int,
        value_bytes: bytes,
        *,
        priority: int | None = None,
    ) -> None:
        payload = encode_write_property(
            object_type,
            instance,
            property_id,
            value_bytes,
            priority=priority,
        )
        frame = self._transact(SVC_WRITE_PROPERTY, payload)
        if frame.pdu_type != PDU_SIMPLE_ACK:
            raise ProtocolError("WriteProperty did not return Simple-ACK")

    def _transact(self, service: int, payload: bytes):
        sock = self._require_sock()
        invoke_id = self._next_invoke()
        apdu = encode_confirmed_request(invoke_id, service, payload)
        sock.sendto(encode_bvlc_npdu(apdu), (self.host, self.port))
        return self._recv_until(
            lambda f: f.invoke_id == invoke_id and f.pdu_type in {PDU_SIMPLE_ACK, PDU_COMPLEX_ACK, PDU_ERROR}
        )

    def _recv_until(self, predicate):
        sock = self._require_sock()
        deadline = self.clock.monotonic() + self.timeout_s
        while True:
            remaining = deadline - self.clock.monotonic()
            # FakeClock does not advance during blocking IO; use socket timeout.
            sock.settimeout(self.timeout_s)
            try:
                datagram, _addr = sock.recvfrom(2048)
            except socket.timeout as exc:
                raise ProtocolTimeoutError("BACnet transaction timed out") from exc
            frame = self._ingest(datagram)
            if frame is None:
                continue
            if frame.pdu_type == PDU_ERROR and predicate(frame):
                raise ProtocolError("BACnet device returned an Error PDU")
            if predicate(frame):
                return frame
            if remaining < -1:
                raise ProtocolTimeoutError("BACnet transaction timed out")

    def _ingest(self, datagram: bytes):
        apdu, _broadcast = decode_bvlc_npdu(datagram)
        frame = decode_apdu(apdu)
        if frame.pdu_type == PDU_UNCONFIRMED and frame.service == SVC_UNCONFIRMED_COV:
            process_id, object_type, instance, value = parse_cov_notification(frame.payload)
            point_id = self._point_for(object_type, instance)
            self._cov.append(CovNotice(point_id=point_id, value=value, process_id=process_id))
            return frame
        return frame

    def _point_for(self, object_type: int, instance: int) -> str:
        for binding in self.store.points():
            if binding.object_type == object_type and binding.instance == instance:
                return binding.point_id
        return f"{object_type}:{instance}"

    def _next_invoke(self) -> int:
        invoke = self._invoke
        self._invoke = 1 if self._invoke >= 255 else self._invoke + 1
        return invoke

    def _require_sock(self) -> socket.socket:
        if self._sock is None:
            raise ProtocolError("BACnet adapter is not connected")
        return self._sock
