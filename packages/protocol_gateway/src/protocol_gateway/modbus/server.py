"""Modbus TCP HIL device with holding/input banks and CRC coverage."""

from __future__ import annotations

import socket
import threading
from dataclasses import dataclass, field

from protocol_gateway.exceptions import ProtocolError, ValidationError
from protocol_gateway.modbus.codec import (
    FC_READ_HOLDING,
    FC_READ_INPUT,
    FC_WRITE_MULTIPLE,
    FC_WRITE_SINGLE,
    decode_mbap,
    encode_exception,
    encode_mbap,
    encode_read_response,
)
from protocol_gateway.modbus.registers import (
    RegisterMap,
    RegisterTable,
    crc_for_registers,
    decode_point,
    encode_point,
)


@dataclass
class ModbusHilDevice:
    register_map: RegisterMap
    host: str = "127.0.0.1"
    port: int = 0
    holding: list[int] = field(default_factory=lambda: [0] * 64)
    inputs: list[int] = field(default_factory=lambda: [0] * 64)
    online: bool = True
    _sock: socket.socket | None = field(default=None, init=False, repr=False)
    _thread: threading.Thread | None = field(default=None, init=False, repr=False)
    _stop: threading.Event = field(default_factory=threading.Event, init=False, repr=False)
    _lock: threading.Lock = field(default_factory=threading.Lock, init=False, repr=False)

    @property
    def bound_port(self) -> int:
        if self._sock is None:
            raise RuntimeError("Modbus HIL device is not started")
        return int(self._sock.getsockname()[1])

    def start(self) -> None:
        sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        sock.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        sock.bind((self.host, self.port))
        sock.listen(8)
        sock.settimeout(0.2)
        self._sock = sock
        self._stop.clear()
        self.refresh_crc()
        self._thread = threading.Thread(target=self._serve, name=f"modbus-{self.register_map.asset_kind.value}", daemon=True)
        self._thread.start()

    def stop(self) -> None:
        self._stop.set()
        if self._thread is not None:
            self._thread.join(timeout=1.5)
        if self._sock is not None:
            self._sock.close()
            self._sock = None

    def set_point(self, name: str, value: float) -> None:
        defn = self.register_map.point(name)
        encoded = encode_point(defn, value)
        bank = self.holding if defn.table == RegisterTable.HOLDING else self.inputs
        with self._lock:
            self._ensure(bank, defn.address + defn.count)
            bank[defn.address : defn.address + defn.count] = encoded
        self.refresh_crc()

    def get_point(self, name: str) -> float:
        defn = self.register_map.point(name)
        bank = self.holding if defn.table == RegisterTable.HOLDING else self.inputs
        with self._lock:
            raw = list(bank[defn.address : defn.address + defn.count])
        return decode_point(defn, raw)

    def refresh_crc(self) -> None:
        if self.register_map.crc_address is None or self.register_map.crc_span is None:
            return
        start, end = self.register_map.crc_span
        bank = self.inputs if self.register_map.crc_table == RegisterTable.INPUT else self.holding
        with self._lock:
            self._ensure(bank, max(end, self.register_map.crc_address + 1))
            crc = crc_for_registers(bank[start:end])
            bank[self.register_map.crc_address] = crc

    def _serve(self) -> None:
        assert self._sock is not None
        while not self._stop.is_set():
            try:
                conn, _addr = self._sock.accept()
            except socket.timeout:
                continue
            except OSError:
                break
            threading.Thread(target=self._client, args=(conn,), daemon=True).start()

    def _client(self, conn: socket.socket) -> None:
        conn.settimeout(1.0)
        try:
            while not self._stop.is_set():
                try:
                    header = _recv_exact(conn, 6)
                    if not header:
                        break
                    length = int.from_bytes(header[4:6], "big")
                    rest = _recv_exact(conn, length)
                    if not rest:
                        break
                except socket.timeout:
                    continue
                if not self.online:
                    continue
                frame = header + rest
                try:
                    transaction_id, unit_id, pdu = decode_mbap(frame)
                    response_pdu = self._handle_pdu(unit_id, pdu)
                except (ProtocolError, ValidationError):
                    continue
                conn.sendall(encode_mbap(transaction_id, unit_id, response_pdu))
        except OSError:
            pass
        finally:
            conn.close()

    def _handle_pdu(self, unit_id: int, pdu: bytes) -> bytes:
        if unit_id not in {0, self.register_map.unit_id}:
            return encode_exception(pdu[0] if pdu else 0, 0x0B)
        if not pdu:
            return encode_exception(0, 0x03)
        function = pdu[0]
        try:
            if function in {FC_READ_HOLDING, FC_READ_INPUT}:
                start = int.from_bytes(pdu[1:3], "big")
                quantity = int.from_bytes(pdu[3:5], "big")
                bank = self.holding if function == FC_READ_HOLDING else self.inputs
                with self._lock:
                    self._ensure(bank, start + quantity)
                    values = list(bank[start : start + quantity])
                return encode_read_response(function, values)
            if function == FC_WRITE_SINGLE:
                address = int.from_bytes(pdu[1:3], "big")
                value = int.from_bytes(pdu[3:5], "big")
                with self._lock:
                    self._ensure(self.holding, address + 1)
                    self.holding[address] = value
                self.refresh_crc()
                return pdu
            if function == FC_WRITE_MULTIPLE:
                start = int.from_bytes(pdu[1:3], "big")
                quantity = int.from_bytes(pdu[3:5], "big")
                byte_count = pdu[5]
                data = pdu[6 : 6 + byte_count]
                if byte_count != quantity * 2:
                    return encode_exception(function, 0x03)
                values = [int.from_bytes(data[i : i + 2], "big") for i in range(0, len(data), 2)]
                with self._lock:
                    self._ensure(self.holding, start + quantity)
                    self.holding[start : start + quantity] = values
                self.refresh_crc()
                return bytes([function]) + pdu[1:5]
        except (IndexError, ValueError):
            return encode_exception(function, 0x03)
        return encode_exception(function, 0x01)

    @staticmethod
    def _ensure(bank: list[int], size: int) -> None:
        if size > len(bank):
            bank.extend([0] * (size - len(bank)))


def _recv_exact(conn: socket.socket, size: int) -> bytes:
    chunks = bytearray()
    while len(chunks) < size:
        piece = conn.recv(size - len(chunks))
        if not piece:
            return b""
        chunks.extend(piece)
    return bytes(chunks)
