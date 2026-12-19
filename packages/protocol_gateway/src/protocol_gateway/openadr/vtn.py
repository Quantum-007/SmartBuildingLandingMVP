"""OpenADR 2.0b VTN hardware-in-the-loop server for Pepco/BGE/PJM events."""

from __future__ import annotations

import threading
from dataclasses import dataclass, field
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import urlparse

from protocol_gateway.openadr.codec import encode_distribute_event
from protocol_gateway.openadr.models import DrEvent


@dataclass
class OpenAdrHilVtn:
    events: list[DrEvent] = field(default_factory=list)
    host: str = "127.0.0.1"
    port: int = 0
    vtn_id: str = "vtn-maryland"
    created_events: list[str] = field(default_factory=list)
    _server: ThreadingHTTPServer | None = field(default=None, init=False, repr=False)
    _thread: threading.Thread | None = field(default=None, init=False, repr=False)

    @property
    def bound_port(self) -> int:
        if self._server is None:
            raise RuntimeError("OpenADR VTN is not started")
        return int(self._server.server_address[1])

    @property
    def base_url(self) -> str:
        return f"http://{self.host}:{self.bound_port}"

    def publish(self, event: DrEvent) -> None:
        self.events = [item for item in self.events if item.event_id != event.event_id]
        self.events.append(event)

    def start(self) -> None:
        vtn = self

        class Handler(BaseHTTPRequestHandler):
            def log_message(self, format: str, *args: object) -> None:  # noqa: A003
                return

            def do_GET(self) -> None:  # noqa: N802
                path = urlparse(self.path).path
                if path in {"/OpenADR2/Simple/2.0b/EiEvent", "/events"}:
                    body = encode_distribute_event(vtn.events, vtn_id=vtn.vtn_id).encode("utf-8")
                    self._send(200, body, "application/xml")
                    return
                if path == "/health":
                    self._send(200, b"ok", "text/plain")
                    return
                self._send(404, b"not found", "text/plain")

            def do_POST(self) -> None:  # noqa: N802
                path = urlparse(self.path).path
                length = int(self.headers.get("Content-Length", "0"))
                payload = self.rfile.read(length).decode("utf-8")
                if path in {"/OpenADR2/Simple/2.0b/EiEvent", "/createdEvent"}:
                    vtn.created_events.append(payload)
                    self._send(200, b"<oadrResponse><responseCode>200</responseCode></oadrResponse>", "application/xml")
                    return
                self._send(404, b"not found", "text/plain")

            def _send(self, code: int, body: bytes, content_type: str) -> None:
                self.send_response(code)
                self.send_header("Content-Type", content_type)
                self.send_header("Content-Length", str(len(body)))
                self.end_headers()
                self.wfile.write(body)

        self._server = ThreadingHTTPServer((self.host, self.port), Handler)
        self._thread = threading.Thread(target=self._server.serve_forever, name="openadr-vtn", daemon=True)
        self._thread.start()

    def stop(self) -> None:
        if self._server is not None:
            self._server.shutdown()
            self._server.server_close()
            self._server = None
        if self._thread is not None:
            self._thread.join(timeout=1.5)
            self._thread = None
