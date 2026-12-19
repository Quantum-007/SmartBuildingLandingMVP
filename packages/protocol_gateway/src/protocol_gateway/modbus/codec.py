"""Modbus TCP MBAP/PDU codec plus CRC-16/MODBUS helpers."""

from __future__ import annotations

import struct
from dataclasses import dataclass

from protocol_gateway.exceptions import ProtocolError, ValidationError

FC_READ_HOLDING = 3
FC_READ_INPUT = 4
FC_WRITE_SINGLE = 6
FC_WRITE_MULTIPLE = 16

MAX_READ_REGISTERS = 125
MAX_WRITE_REGISTERS = 123


def crc16_modbus(data: bytes) -> int:
    crc = 0xFFFF
    for byte in data:
        crc ^= byte
        for _ in range(8):
            if crc & 0x0001:
                crc = (crc >> 1) ^ 0xA001
            else:
                crc >>= 1
    return crc & 0xFFFF


def append_crc(data: bytes) -> bytes:
    crc = crc16_modbus(data)
    return data + bytes([crc & 0xFF, (crc >> 8) & 0xFF])


def validate_crc(frame: bytes) -> None:
    if len(frame) < 3:
        raise ValidationError("CRC frame too short")
    expected = crc16_modbus(frame[:-2])
    received = frame[-2] | (frame[-1] << 8)
    if expected != received:
        raise ValidationError(f"Modbus CRC mismatch: expected {expected:#06x}, got {received:#06x}")


@dataclass(frozen=True)
class ModbusRequest:
    transaction_id: int
    unit_id: int
    function: int
    payload: bytes


@dataclass(frozen=True)
class ModbusResponse:
    transaction_id: int
    unit_id: int
    function: int
    payload: bytes

    @property
    def is_exception(self) -> bool:
        return bool(self.function & 0x80)


def encode_mbap(transaction_id: int, unit_id: int, pdu: bytes) -> bytes:
    length = 1 + len(pdu)
    return (
        transaction_id.to_bytes(2, "big")
        + (0).to_bytes(2, "big")
        + length.to_bytes(2, "big")
        + bytes([unit_id & 0xFF])
        + pdu
    )


def decode_mbap(frame: bytes) -> tuple[int, int, bytes]:
    if len(frame) < 8:
        raise ProtocolError("Modbus TCP frame too short")
    transaction_id = int.from_bytes(frame[0:2], "big")
    protocol_id = int.from_bytes(frame[2:4], "big")
    length = int.from_bytes(frame[4:6], "big")
    if protocol_id != 0:
        raise ProtocolError("Modbus protocol id must be 0")
    if length != len(frame) - 6:
        raise ProtocolError("Modbus MBAP length mismatch")
    unit_id = frame[6]
    return transaction_id, unit_id, frame[7:]


def encode_read(function: int, start: int, quantity: int) -> bytes:
    if function not in {FC_READ_HOLDING, FC_READ_INPUT}:
        raise ProtocolError("Unsupported read function")
    if not 1 <= quantity <= MAX_READ_REGISTERS:
        raise ValidationError("Read quantity out of range")
    _check_address(start, quantity)
    return bytes([function]) + start.to_bytes(2, "big") + quantity.to_bytes(2, "big")


def encode_write_single(address: int, value: int) -> bytes:
    _check_address(address, 1)
    return bytes([FC_WRITE_SINGLE]) + address.to_bytes(2, "big") + (value & 0xFFFF).to_bytes(2, "big")


def encode_write_multiple(start: int, values: list[int]) -> bytes:
    if not 1 <= len(values) <= MAX_WRITE_REGISTERS:
        raise ValidationError("Write quantity out of range")
    _check_address(start, len(values))
    payload = b"".join((value & 0xFFFF).to_bytes(2, "big") for value in values)
    return (
        bytes([FC_WRITE_MULTIPLE])
        + start.to_bytes(2, "big")
        + len(values).to_bytes(2, "big")
        + bytes([len(payload)])
        + payload
    )


def decode_read_response(function: int, payload: bytes) -> list[int]:
    if not payload:
        raise ProtocolError("Empty Modbus read response")
    if payload[0] & 0x80:
        code = payload[1] if len(payload) > 1 else 0
        raise ProtocolError(f"Modbus exception {code} on function {function}")
    if payload[0] != function:
        raise ProtocolError("Modbus function mismatch")
    if len(payload) < 2:
        raise ProtocolError("Truncated Modbus read response")
    byte_count = payload[1]
    data = payload[2:]
    if byte_count != len(data) or byte_count % 2:
        raise ProtocolError("Modbus byte count mismatch")
    return [int.from_bytes(data[i : i + 2], "big") for i in range(0, len(data), 2)]


def encode_read_response(function: int, registers: list[int]) -> bytes:
    data = b"".join((value & 0xFFFF).to_bytes(2, "big") for value in registers)
    return bytes([function, len(data)]) + data


def encode_exception(function: int, code: int) -> bytes:
    return bytes([function | 0x80, code & 0xFF])


def registers_to_crc_bytes(registers: list[int]) -> bytes:
    return b"".join((value & 0xFFFF).to_bytes(2, "big") for value in registers)


def pack_scaled_int16(value: float, scale: float, offset: float = 0.0) -> int:
    raw = int(round((value - offset) / scale))
    if not -32768 <= raw <= 32767:
        raise ValidationError("Scaled int16 overflow")
    return raw & 0xFFFF


def unpack_scaled_int16(register: int, scale: float, offset: float = 0.0) -> float:
    signed = register - 0x10000 if register & 0x8000 else register
    return signed * scale + offset


def pack_uint16(value: float, scale: float, offset: float = 0.0) -> int:
    raw = int(round((value - offset) / scale))
    if not 0 <= raw <= 0xFFFF:
        raise ValidationError("Scaled uint16 overflow")
    return raw


def unpack_uint16(register: int, scale: float, offset: float = 0.0) -> float:
    return register * scale + offset


def pack_float32(value: float) -> list[int]:
    raw = struct.pack(">f", float(value))
    return [int.from_bytes(raw[0:2], "big"), int.from_bytes(raw[2:4], "big")]


def unpack_float32(registers: list[int]) -> float:
    if len(registers) != 2:
        raise ValidationError("float32 requires two registers")
    raw = registers[0].to_bytes(2, "big") + registers[1].to_bytes(2, "big")
    return struct.unpack(">f", raw)[0]


def pack_int32(value: int) -> list[int]:
    raw = int(value).to_bytes(4, "big", signed=True)
    return [int.from_bytes(raw[0:2], "big"), int.from_bytes(raw[2:4], "big")]


def unpack_int32(registers: list[int]) -> int:
    if len(registers) != 2:
        raise ValidationError("int32 requires two registers")
    raw = registers[0].to_bytes(2, "big") + registers[1].to_bytes(2, "big")
    return int.from_bytes(raw, "big", signed=True)


def _check_address(start: int, quantity: int) -> None:
    if start < 0 or start > 0xFFFF:
        raise ValidationError("Register address out of range")
    if start + quantity - 1 > 0xFFFF:
        raise ValidationError("Register range exceeds 16-bit address space")
