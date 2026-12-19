"""Minimal but wire-correct BACnet/IP codec for the services this gateway uses."""

from __future__ import annotations

import struct
from dataclasses import dataclass
from typing import Any

from protocol_gateway.exceptions import ProtocolError

BVLC_TYPE = 0x81
BVLC_UNICAST = 0x0A
BVLC_BROADCAST = 0x0B

PDU_CONFIRMED = 0x00
PDU_UNCONFIRMED = 0x10
PDU_SIMPLE_ACK = 0x20
PDU_COMPLEX_ACK = 0x30
PDU_ERROR = 0x50

SVC_I_AM = 0
SVC_CONFIRMED_COV = 1
SVC_UNCONFIRMED_COV = 2
SVC_SUBSCRIBE_COV = 5
SVC_WHO_IS = 8
SVC_READ_PROPERTY = 12
SVC_WRITE_PROPERTY = 15

MAX_APDU = 1476


@dataclass(frozen=True)
class BacnetFrame:
    invoke_id: int | None
    pdu_type: int
    service: int
    payload: bytes
    broadcast: bool = False


def encode_bvlc_npdu(apdu: bytes, *, broadcast: bool = False, expecting_reply: bool = True) -> bytes:
    npdu = bytes([0x01, 0x04 if expecting_reply else 0x00]) + apdu
    function = BVLC_BROADCAST if broadcast else BVLC_UNICAST
    length = 4 + len(npdu)
    return bytes([BVLC_TYPE, function]) + length.to_bytes(2, "big") + npdu


def decode_bvlc_npdu(datagram: bytes) -> tuple[bytes, bool]:
    if len(datagram) < 6:
        raise ProtocolError("BACnet datagram too short")
    if datagram[0] != BVLC_TYPE:
        raise ProtocolError("Not a BACnet/IP BVLC frame")
    function = datagram[1]
    length = int.from_bytes(datagram[2:4], "big")
    if length != len(datagram):
        raise ProtocolError("BVLC length mismatch")
    if function not in {BVLC_UNICAST, BVLC_BROADCAST}:
        raise ProtocolError(f"Unsupported BVLC function {function:#x}")
    if datagram[4] != 0x01:
        raise ProtocolError("Unsupported NPDU version")
    control = datagram[5]
    offset = 6
    if control & 0x20:  # destination specifier
        if len(datagram) < offset + 3:
            raise ProtocolError("Truncated NPDU destination")
        dlen = datagram[offset + 2]
        offset += 3 + dlen + 1
    if control & 0x08:  # source specifier
        if len(datagram) < offset + 3:
            raise ProtocolError("Truncated NPDU source")
        slen = datagram[offset + 2]
        offset += 3 + slen
    if offset > len(datagram):
        raise ProtocolError("NPDU truncated")
    return datagram[offset:], function == BVLC_BROADCAST


def encode_object_id(object_type: int, instance: int) -> bytes:
    if not 0 <= object_type <= 0x3FF:
        raise ProtocolError("BACnet object type out of range")
    if not 0 <= instance <= 0x3FFFFF:
        raise ProtocolError("BACnet instance out of range")
    return (((object_type & 0x3FF) << 22) | (instance & 0x3FFFFF)).to_bytes(4, "big")


def decode_object_id(raw: bytes) -> tuple[int, int]:
    if len(raw) != 4:
        raise ProtocolError("Object identifier must be 4 bytes")
    value = int.from_bytes(raw, "big")
    return (value >> 22) & 0x3FF, value & 0x3FFFFF


def _app_tag(tag: int, payload: bytes) -> bytes:
    length = len(payload)
    if length <= 4:
        return bytes([(tag << 4) | length]) + payload
    if length <= 253:
        return bytes([(tag << 4) | 0x05, length]) + payload
    raise ProtocolError("Application payload too large")


def encode_null() -> bytes:
    return bytes([0x00])


def encode_boolean(value: bool) -> bytes:
    return bytes([0x11 if value else 0x10])


def encode_unsigned(value: int) -> bytes:
    if value < 0:
        raise ProtocolError("Unsigned value cannot be negative")
    if value <= 0xFF:
        payload = bytes([value])
    elif value <= 0xFFFF:
        payload = value.to_bytes(2, "big")
    elif value <= 0xFFFFFF:
        payload = value.to_bytes(3, "big")
    else:
        payload = value.to_bytes(4, "big")
    return _app_tag(2, payload)


def encode_real(value: float) -> bytes:
    return _app_tag(4, struct.pack(">f", float(value)))


def encode_enumerated(value: int) -> bytes:
    return _app_tag(9, bytes([value]) if value <= 0xFF else value.to_bytes(2, "big"))


def encode_character_string(value: str) -> bytes:
    raw = value.encode("utf-8")
    return _app_tag(7, bytes([0x00]) + raw)


def encode_object_id_app(object_type: int, instance: int) -> bytes:
    return _app_tag(12, encode_object_id(object_type, instance))


def encode_context(tag: int, payload: bytes) -> bytes:
    length = len(payload)
    if length <= 4:
        return bytes([((tag & 0x0F) << 4) | 0x08 | length]) + payload
    if length <= 253:
        return bytes([((tag & 0x0F) << 4) | 0x08 | 0x05, length]) + payload
    raise ProtocolError("Context payload too large")


def encode_opening(tag: int) -> bytes:
    return bytes([((tag & 0x0F) << 4) | 0x0E])


def encode_closing(tag: int) -> bytes:
    return bytes([((tag & 0x0F) << 4) | 0x0F])


@dataclass
class Tag:
    context: bool
    number: int
    payload: bytes
    opening: bool = False
    closing: bool = False


def decode_tag(data: bytes, offset: int = 0) -> tuple[Tag, int]:
    if offset >= len(data):
        raise ProtocolError("Unexpected end of BACnet tags")
    header = data[offset]
    offset += 1
    context = bool(header & 0x08)
    number = (header >> 4) & 0x0F
    lvt = header & 0x07
    if context and lvt == 0x06:
        return Tag(True, number, b"", opening=True), offset
    if context and lvt == 0x07:
        return Tag(True, number, b"", closing=True), offset
    if (not context) and number == 1:
        return Tag(False, 1, bytes([lvt])), offset
    if (not context) and number == 0:
        return Tag(False, 0, b""), offset
    length = lvt
    if lvt == 5:
        if offset >= len(data):
            raise ProtocolError("Missing extended tag length")
        length = data[offset]
        offset += 1
        if length == 254:
            if offset + 2 > len(data):
                raise ProtocolError("Missing 16-bit tag length")
            length = int.from_bytes(data[offset : offset + 2], "big")
            offset += 2
    if offset + length > len(data):
        raise ProtocolError("Tag payload truncated")
    payload = data[offset : offset + length]
    return Tag(context, number, payload), offset + length


def decode_application_value(tag: Tag) -> Any:
    if tag.context:
        raise ProtocolError("Expected application tag")
    if tag.number == 0:
        return None
    if tag.number == 1:
        return bool(tag.payload[0]) if tag.payload else False
    if tag.number == 2:
        return int.from_bytes(tag.payload, "big")
    if tag.number == 3:
        return int.from_bytes(tag.payload, "big", signed=True)
    if tag.number == 4:
        if len(tag.payload) != 4:
            raise ProtocolError("REAL must be 4 bytes")
        return struct.unpack(">f", tag.payload)[0]
    if tag.number == 7:
        if not tag.payload:
            raise ProtocolError("Empty character string")
        return tag.payload[1:].decode("utf-8")
    if tag.number == 9:
        return int.from_bytes(tag.payload, "big")
    if tag.number == 12:
        return decode_object_id(tag.payload)
    raise ProtocolError(f"Unsupported application tag {tag.number}")


def encode_confirmed_request(invoke_id: int, service: int, payload: bytes) -> bytes:
    return bytes([PDU_CONFIRMED, 0x05, invoke_id & 0xFF, service & 0xFF]) + payload


def encode_unconfirmed(service: int, payload: bytes) -> bytes:
    return bytes([PDU_UNCONFIRMED, service & 0xFF]) + payload


def encode_simple_ack(invoke_id: int, service: int) -> bytes:
    return bytes([PDU_SIMPLE_ACK, invoke_id & 0xFF, service & 0xFF])


def encode_complex_ack(invoke_id: int, service: int, payload: bytes) -> bytes:
    return bytes([PDU_COMPLEX_ACK, invoke_id & 0xFF, service & 0xFF]) + payload


def encode_error(invoke_id: int, service: int, error_class: int = 2, error_code: int = 31) -> bytes:
    return (
        bytes([PDU_ERROR, invoke_id & 0xFF, service & 0xFF])
        + encode_enumerated(error_class)
        + encode_enumerated(error_code)
    )


def decode_apdu(apdu: bytes) -> BacnetFrame:
    if not apdu:
        raise ProtocolError("Empty APDU")
    pdu_type = apdu[0] & 0xF0
    if pdu_type == PDU_CONFIRMED:
        if len(apdu) < 4:
            raise ProtocolError("Truncated confirmed request")
        return BacnetFrame(apdu[2], pdu_type, apdu[3], apdu[4:])
    if pdu_type == PDU_UNCONFIRMED:
        if len(apdu) < 2:
            raise ProtocolError("Truncated unconfirmed request")
        return BacnetFrame(None, pdu_type, apdu[1], apdu[2:])
    if pdu_type in {PDU_SIMPLE_ACK, PDU_COMPLEX_ACK, PDU_ERROR}:
        if len(apdu) < 3:
            raise ProtocolError("Truncated ACK/ERROR")
        return BacnetFrame(apdu[1], pdu_type, apdu[2], apdu[3:])
    raise ProtocolError(f"Unsupported PDU type {pdu_type:#x}")


def encode_read_property(object_type: int, instance: int, property_id: int, index: int | None = None) -> bytes:
    payload = encode_context(0, encode_object_id(object_type, instance))
    payload += encode_context(1, bytes([property_id]) if property_id <= 0xFF else property_id.to_bytes(2, "big"))
    if index is not None:
        payload += encode_context(2, bytes([index]) if index <= 0xFF else index.to_bytes(2, "big"))
    return payload


def encode_write_property(
    object_type: int,
    instance: int,
    property_id: int,
    value_bytes: bytes,
    *,
    priority: int | None = None,
    index: int | None = None,
) -> bytes:
    payload = encode_context(0, encode_object_id(object_type, instance))
    payload += encode_context(1, bytes([property_id]) if property_id <= 0xFF else property_id.to_bytes(2, "big"))
    if index is not None:
        payload += encode_context(2, bytes([index]) if index <= 0xFF else index.to_bytes(2, "big"))
    payload += encode_opening(3) + value_bytes + encode_closing(3)
    if priority is not None:
        if not 1 <= priority <= 16:
            raise ProtocolError("BACnet priority must be 1..16")
        payload += encode_context(4, bytes([priority]))
    return payload


def encode_subscribe_cov(
    process_id: int,
    object_type: int,
    instance: int,
    *,
    confirmed: bool = False,
    lifetime_s: int = 60,
) -> bytes:
    payload = encode_context(0, process_id.to_bytes(1 if process_id <= 0xFF else 2, "big"))
    payload += encode_context(1, encode_object_id(object_type, instance))
    payload += encode_context(2, bytes([0x01 if confirmed else 0x00]))
    payload += encode_context(3, lifetime_s.to_bytes(1 if lifetime_s <= 0xFF else 2, "big"))
    return payload


def encode_who_is() -> bytes:
    return b""


def encode_i_am(device_instance: int, vendor_id: int = 999) -> bytes:
    return (
        encode_object_id_app(8, device_instance)
        + encode_unsigned(MAX_APDU)
        + encode_enumerated(3)
        + encode_unsigned(vendor_id)
    )


def parse_read_property_request(payload: bytes) -> tuple[int, int, int, int | None]:
    offset = 0
    tag, offset = decode_tag(payload, offset)
    object_type, instance = decode_object_id(tag.payload)
    tag, offset = decode_tag(payload, offset)
    property_id = int.from_bytes(tag.payload, "big")
    index = None
    if offset < len(payload):
        tag, offset = decode_tag(payload, offset)
        if tag.context and tag.number == 2:
            index = int.from_bytes(tag.payload, "big")
    return object_type, instance, property_id, index


def parse_write_property_request(payload: bytes) -> tuple[int, int, int, Any, int | None, int | None]:
    offset = 0
    tag, offset = decode_tag(payload, offset)
    object_type, instance = decode_object_id(tag.payload)
    tag, offset = decode_tag(payload, offset)
    property_id = int.from_bytes(tag.payload, "big")
    index = None
    tag, offset = decode_tag(payload, offset)
    if tag.context and tag.number == 2 and not tag.opening:
        index = int.from_bytes(tag.payload, "big")
        tag, offset = decode_tag(payload, offset)
    if not (tag.opening and tag.number == 3):
        raise ProtocolError("WriteProperty missing opening tag 3")
    value_tag, offset = decode_tag(payload, offset)
    value = decode_application_value(value_tag)
    tag, offset = decode_tag(payload, offset)
    if not (tag.closing and tag.number == 3):
        raise ProtocolError("WriteProperty missing closing tag 3")
    priority = None
    if offset < len(payload):
        tag, offset = decode_tag(payload, offset)
        if tag.context and tag.number == 4:
            priority = int.from_bytes(tag.payload, "big")
    return object_type, instance, property_id, value, priority, index


def parse_subscribe_cov_request(payload: bytes) -> tuple[int, int, int, bool, int]:
    offset = 0
    tag, offset = decode_tag(payload, offset)
    process_id = int.from_bytes(tag.payload, "big")
    tag, offset = decode_tag(payload, offset)
    object_type, instance = decode_object_id(tag.payload)
    confirmed = False
    lifetime = 0
    if offset < len(payload):
        tag, offset = decode_tag(payload, offset)
        if tag.context and tag.number == 2:
            confirmed = bool(tag.payload[0]) if tag.payload else False
    if offset < len(payload):
        tag, offset = decode_tag(payload, offset)
        if tag.context and tag.number == 3:
            lifetime = int.from_bytes(tag.payload, "big")
    return process_id, object_type, instance, confirmed, lifetime


def encode_read_property_ack(
    object_type: int,
    instance: int,
    property_id: int,
    value_bytes: bytes,
    index: int | None = None,
) -> bytes:
    payload = encode_context(0, encode_object_id(object_type, instance))
    payload += encode_context(1, bytes([property_id]) if property_id <= 0xFF else property_id.to_bytes(2, "big"))
    if index is not None:
        payload += encode_context(2, bytes([index]) if index <= 0xFF else index.to_bytes(2, "big"))
    payload += encode_opening(3) + value_bytes + encode_closing(3)
    return payload


def parse_read_property_ack(payload: bytes) -> Any:
    offset = 0
    _, offset = decode_tag(payload, offset)
    _, offset = decode_tag(payload, offset)
    tag, offset = decode_tag(payload, offset)
    if tag.context and tag.number == 2 and not tag.opening:
        tag, offset = decode_tag(payload, offset)
    if not tag.opening:
        raise ProtocolError("ReadProperty-ACK missing value opener")
    values: list[Any] = []
    while offset < len(payload):
        tag, offset = decode_tag(payload, offset)
        if tag.closing:
            break
        values.append(decode_application_value(tag))
    if not values:
        return None
    if len(values) == 1:
        return values[0]
    return values


def encode_cov_notification(
    process_id: int,
    device_instance: int,
    object_type: int,
    instance: int,
    present_value: float,
    time_remaining: int,
) -> bytes:
    payload = encode_context(0, process_id.to_bytes(1 if process_id <= 0xFF else 2, "big"))
    payload += encode_context(1, encode_object_id(8, device_instance))
    payload += encode_context(2, encode_object_id(object_type, instance))
    payload += encode_context(3, time_remaining.to_bytes(1 if time_remaining <= 0xFF else 2, "big"))
    payload += encode_opening(4)
    payload += encode_opening(0)  # simplified property value pair wrapper is flattened below
    # propertyIdentifier present-value
    payload += encode_context(0, bytes([85]))
    payload += encode_opening(2) + encode_real(present_value) + encode_closing(2)
    payload += encode_closing(0)
    payload += encode_closing(4)
    return payload


def parse_cov_notification(payload: bytes) -> tuple[int, int, int, float]:
    offset = 0
    tag, offset = decode_tag(payload, offset)
    process_id = int.from_bytes(tag.payload, "big")
    _, offset = decode_tag(payload, offset)  # initiating device
    tag, offset = decode_tag(payload, offset)
    object_type, instance = decode_object_id(tag.payload)
    _, offset = decode_tag(payload, offset)  # time remaining
    present = 0.0
    while offset < len(payload):
        tag, offset = decode_tag(payload, offset)
        if not tag.context and tag.number == 4:
            present = float(decode_application_value(tag))
            break
    return process_id, object_type, instance, present
