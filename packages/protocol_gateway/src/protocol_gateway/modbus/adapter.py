"""Modbus TCP adapter with typed maps, CRC/bounds checks, and batching."""

from __future__ import annotations

import socket
from dataclasses import dataclass, field

from protocol_gateway.clock import Clock, SystemClock
from protocol_gateway.exceptions import ProtocolError, ProtocolTimeoutError, ValidationError
from protocol_gateway.interfaces import ProtocolAdapter
from protocol_gateway.modbus.codec import (
    FC_READ_HOLDING,
    FC_READ_INPUT,
    FC_WRITE_MULTIPLE,
    FC_WRITE_SINGLE,
    decode_mbap,
    decode_read_response,
    encode_mbap,
    encode_read,
    encode_write_multiple,
    encode_write_single,
)
from protocol_gateway.modbus.registers import (
    RegisterMap,
    RegisterTable,
    coalesce_ranges,
    crc_for_registers,
    decode_point,
    encode_point,
)
from protocol_gateway.safety import clamp_named
from protocol_gateway.types import ProtocolKind, Quality, TelemetryPoint, WriteResult


@dataclass
class ModbusTcpAdapter(ProtocolAdapter):
    host: str
    port: int
    register_map: RegisterMap
    timeout_s: float = 1.0
    clock: Clock = field(default_factory=SystemClock)
    kind: ProtocolKind = field(default=ProtocolKind.MODBUS_TCP, init=False)
    _sock: socket.socket | None = field(default=None, init=False, repr=False)
    _txid: int = field(default=1, init=False, repr=False)

    def connect(self) -> None:
        sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        sock.settimeout(self.timeout_s)
        sock.connect((self.host, self.port))
        self._sock = sock

    def close(self) -> None:
        if self._sock is not None:
            try:
                self._sock.close()
            finally:
                self._sock = None

    def heartbeat(self) -> bool:
        try:
            first = next(iter(self.register_map.points.values()))
            self.read(first.name)
            return True
        except (ProtocolError, ProtocolTimeoutError, ValidationError, OSError, StopIteration):
            return False

    def read(self, point_id: str) -> TelemetryPoint:
        values = self.read_many([point_id])
        return values[0]

    def read_many(self, point_ids: list[str] | tuple[str, ...]) -> list[TelemetryPoint]:
        defs = [self.register_map.point(name) for name in point_ids]
        by_table: dict[RegisterTable, list] = {RegisterTable.HOLDING: [], RegisterTable.INPUT: []}
        for defn in defs:
            by_table[defn.table].append(defn)
        banks: dict[RegisterTable, dict[int, int]] = {RegisterTable.HOLDING: {}, RegisterTable.INPUT: {}}
        for table, group in by_table.items():
            if not group:
                continue
            ranges = coalesce_ranges([(d.address, d.count) for d in group])
            function = FC_READ_HOLDING if table == RegisterTable.HOLDING else FC_READ_INPUT
            for start, count in ranges:
                registers = self._read_registers(function, start, count)
                for offset, value in enumerate(registers):
                    banks[table][start + offset] = value
        self._validate_crc()
        now = self.clock.now()
        points: list[TelemetryPoint] = []
        for defn in defs:
            raw = [banks[defn.table][defn.address + i] for i in range(defn.count)]
            value = decode_point(defn, raw)
            points.append(
                TelemetryPoint(
                    point_id=defn.name,
                    value=value,
                    unit=defn.unit,
                    timestamp=now,
                    quality=Quality.GOOD,
                    source=self.kind,
                    asset_id=defn.name.split(".", 1)[0],
                )
            )
        return points

    def write(self, point_id: str, value: float, **kwargs: object) -> WriteResult:
        return self.write_many([(point_id, value)])[0]

    def write_many(self, items: list[tuple[str, float]] | tuple[tuple[str, float], ...]) -> list[WriteResult]:
        prepared: list[tuple[object, float, float, bool]] = []
        writes: dict[int, int] = {}
        results: list[WriteResult] = []
        for point_id, value in items:
            defn = self.register_map.point(point_id)
            if not defn.writable or defn.table != RegisterTable.HOLDING:
                raise ValidationError(f"{point_id} is not writable")
            applied, clamped = clamp_named(defn.clamp_key or point_id, float(value))
            if defn.minimum is not None:
                applied = max(applied, defn.minimum)
            if defn.maximum is not None:
                applied = min(applied, defn.maximum)
            encoded = encode_point(defn, applied)
            for offset, register in enumerate(encoded):
                writes[defn.address + offset] = register
            prepared.append((defn, float(value), applied, clamped or applied != float(value)))
        if writes:
            self._write_batched(writes)
        for defn, requested, applied, clamped in prepared:
            results.append(
                WriteResult(
                    point_id=defn.name,
                    requested=requested,
                    applied=applied,
                    clamped=clamped,
                    message="clamped to safety envelope" if clamped else "written",
                )
            )
        return results

    def _validate_crc(self) -> None:
        mapping = self.register_map
        if mapping.crc_address is None or mapping.crc_span is None:
            return
        start, end = mapping.crc_span
        function = FC_READ_INPUT if mapping.crc_table == RegisterTable.INPUT else FC_READ_HOLDING
        span = self._read_registers(function, start, end - start)
        crc_reg = self._read_registers(function, mapping.crc_address, 1)[0]
        expected = crc_for_registers(span)
        if crc_reg != expected:
            raise ValidationError(
                f"Modbus CRC register mismatch: expected {expected:#06x}, device reported {crc_reg:#06x}"
            )

    def _read_registers(self, function: int, start: int, quantity: int) -> list[int]:
        pdu = encode_read(function, start, quantity)
        response = self._transact(pdu)
        return decode_read_response(function, response)

    def _write_batched(self, writes: dict[int, int]) -> None:
        addresses = sorted(writes)
        groups: list[list[int]] = []
        current = [addresses[0]]
        for address in addresses[1:]:
            if address == current[-1] + 1 and len(current) < 123:
                current.append(address)
            else:
                groups.append(current)
                current = [address]
        groups.append(current)
        for group in groups:
            values = [writes[address] for address in group]
            if len(group) == 1:
                pdu = encode_write_single(group[0], values[0])
            else:
                pdu = encode_write_multiple(group[0], values)
            response = self._transact(pdu)
            if response[0] & 0x80:
                raise ProtocolError(f"Modbus write exception {response[1]}")

    def _transact(self, pdu: bytes) -> bytes:
        sock = self._require_sock()
        txid = self._next_txid()
        frame = encode_mbap(txid, self.register_map.unit_id, pdu)
        try:
            sock.sendall(frame)
            header = _recv_exact(sock, 6)
            length = int.from_bytes(header[4:6], "big")
            rest = _recv_exact(sock, length)
        except socket.timeout as exc:
            raise ProtocolTimeoutError("Modbus transaction timed out") from exc
        except OSError:
            self.close()
            self.connect()
            sock = self._require_sock()
            try:
                sock.sendall(frame)
                header = _recv_exact(sock, 6)
                length = int.from_bytes(header[4:6], "big")
                rest = _recv_exact(sock, length)
            except socket.timeout as retry_exc:
                raise ProtocolTimeoutError("Modbus transaction timed out") from retry_exc
            except OSError as retry_exc:
                raise ProtocolError(f"Modbus socket error: {retry_exc}") from retry_exc
        rx_txid, unit_id, response = decode_mbap(header + rest)
        if rx_txid != txid:
            raise ProtocolError("Modbus transaction id mismatch")
        if unit_id != self.register_map.unit_id:
            raise ProtocolError("Modbus unit id mismatch")
        if response and response[0] & 0x80:
            raise ProtocolError(f"Modbus exception {response[1] if len(response) > 1 else 0}")
        return response

    def _next_txid(self) -> int:
        txid = self._txid
        self._txid = 1 if self._txid >= 0xFFFF else self._txid + 1
        return txid

    def _require_sock(self) -> socket.socket:
        if self._sock is None:
            raise ProtocolError("Modbus adapter is not connected")
        return self._sock


def _recv_exact(sock: socket.socket, size: int) -> bytes:
    chunks = bytearray()
    while len(chunks) < size:
        piece = sock.recv(size - len(chunks))
        if not piece:
            raise ProtocolError("Modbus connection closed")
        chunks.extend(piece)
    return bytes(chunks)
