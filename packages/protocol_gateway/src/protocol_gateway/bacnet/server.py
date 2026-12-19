"""In-process BACnet/IP device used by the HIL simulator."""

from __future__ import annotations

import socket
import threading
import time
from dataclasses import dataclass, field

from protocol_gateway.bacnet.codec import (
    PDU_CONFIRMED,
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
    encode_complex_ack,
    encode_cov_notification,
    encode_error,
    encode_i_am,
    encode_read_property_ack,
    encode_simple_ack,
    encode_unconfirmed,
    parse_read_property_request,
    parse_subscribe_cov_request,
    parse_write_property_request,
)
from protocol_gateway.bacnet.objects import BacnetObjectStore, apply_write
from protocol_gateway.exceptions import ProtocolError


@dataclass
class CovSubscription:
    address: tuple[str, int]
    process_id: int
    object_type: int
    instance: int
    lifetime_s: int
    expires_at: float
    last_value: float


@dataclass
class BacnetHilDevice:
    store: BacnetObjectStore
    host: str = "127.0.0.1"
    port: int = 0
    timeout_s: float = 0.2
    _sock: socket.socket | None = field(default=None, init=False, repr=False)
    _thread: threading.Thread | None = field(default=None, init=False, repr=False)
    _stop: threading.Event = field(default_factory=threading.Event, init=False, repr=False)
    _subs: list[CovSubscription] = field(default_factory=list, init=False, repr=False)
    _lock: threading.Lock = field(default_factory=threading.Lock, init=False, repr=False)
    online: bool = True

    @property
    def bound_port(self) -> int:
        if self._sock is None:
            raise RuntimeError("BACnet HIL device is not started")
        return int(self._sock.getsockname()[1])

    def start(self) -> None:
        sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        sock.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        sock.bind((self.host, self.port))
        sock.settimeout(self.timeout_s)
        self._sock = sock
        self._stop.clear()
        self._thread = threading.Thread(target=self._serve, name=f"bacnet-{self.store.device_name}", daemon=True)
        self._thread.start()

    def stop(self) -> None:
        self._stop.set()
        if self._thread is not None:
            self._thread.join(timeout=1.5)
        if self._sock is not None:
            self._sock.close()
            self._sock = None

    def notify_changes(self) -> None:
        """Emit COV notifications for subscribed objects whose value moved."""
        if self._sock is None or not self.online:
            return
        now = time.monotonic()
        with self._lock:
            live: list[CovSubscription] = []
            for sub in self._subs:
                if sub.lifetime_s and now > sub.expires_at:
                    continue
                obj = self.store.get(sub.object_type, sub.instance)
                current = obj.present_value
                if abs(current - sub.last_value) + 1e-9 >= obj.cov_increment:
                    remaining = 0 if not sub.lifetime_s else max(0, int(sub.expires_at - now))
                    payload = encode_cov_notification(
                        sub.process_id,
                        self.store.device_instance,
                        sub.object_type,
                        sub.instance,
                        current,
                        remaining,
                    )
                    apdu = encode_unconfirmed(SVC_UNCONFIRMED_COV, payload)
                    self._sock.sendto(encode_bvlc_npdu(apdu, expecting_reply=False), sub.address)
                    sub.last_value = current
                live.append(sub)
            self._subs = live

    def _serve(self) -> None:
        assert self._sock is not None
        while not self._stop.is_set():
            try:
                datagram, address = self._sock.recvfrom(2048)
            except socket.timeout:
                self.notify_changes()
                continue
            except OSError:
                break
            if not self.online:
                continue
            try:
                apdu, _broadcast = decode_bvlc_npdu(datagram)
                frame = decode_apdu(apdu)
                reply = self._handle(frame, address)
            except ProtocolError:
                continue
            if reply is not None:
                self._sock.sendto(reply, address)
            self.notify_changes()

    def _handle(self, frame, address: tuple[str, int]) -> bytes | None:
        if frame.pdu_type == PDU_UNCONFIRMED and frame.service == SVC_WHO_IS:
            apdu = encode_unconfirmed(SVC_I_AM, encode_i_am(self.store.device_instance))
            return encode_bvlc_npdu(apdu, expecting_reply=False)
        if frame.pdu_type != PDU_CONFIRMED or frame.invoke_id is None:
            return None
        try:
            if frame.service == SVC_READ_PROPERTY:
                object_type, instance, property_id, index = parse_read_property_request(frame.payload)
                obj = self.store.get(object_type, instance)
                value_bytes = obj.encode_property(property_id, index)
                ack = encode_complex_ack(
                    frame.invoke_id,
                    SVC_READ_PROPERTY,
                    encode_read_property_ack(object_type, instance, property_id, value_bytes, index),
                )
                return encode_bvlc_npdu(ack, expecting_reply=False)
            if frame.service == SVC_WRITE_PROPERTY:
                object_type, instance, property_id, value, priority, index = parse_write_property_request(
                    frame.payload
                )
                obj = self.store.get(object_type, instance)
                apply_write(obj, property_id, value, priority, index)
                return encode_bvlc_npdu(
                    encode_simple_ack(frame.invoke_id, SVC_WRITE_PROPERTY),
                    expecting_reply=False,
                )
            if frame.service == SVC_SUBSCRIBE_COV:
                process_id, object_type, instance, _confirmed, lifetime = parse_subscribe_cov_request(
                    frame.payload
                )
                obj = self.store.get(object_type, instance)
                expires = time.monotonic() + (lifetime if lifetime else 8 * 3600)
                with self._lock:
                    self._subs = [
                        sub
                        for sub in self._subs
                        if not (
                            sub.address == address
                            and sub.process_id == process_id
                            and sub.object_type == object_type
                            and sub.instance == instance
                        )
                    ]
                    if lifetime != 0 or True:
                        # lifetime 0 means cancel in BACnet; treat missing/zero after explicit cancel payload.
                        pass
                    self._subs.append(
                        CovSubscription(
                            address=address,
                            process_id=process_id,
                            object_type=object_type,
                            instance=instance,
                            lifetime_s=lifetime,
                            expires_at=expires,
                            last_value=obj.present_value,
                        )
                    )
                return encode_bvlc_npdu(
                    encode_simple_ack(frame.invoke_id, SVC_SUBSCRIBE_COV),
                    expecting_reply=False,
                )
        except ProtocolError:
            return encode_bvlc_npdu(
                encode_error(frame.invoke_id, frame.service),
                expecting_reply=False,
            )
        return encode_bvlc_npdu(encode_error(frame.invoke_id, frame.service, 2, 9), expecting_reply=False)
