"""IEEE 2030.5 HIL server publishing neighborhood DER programs."""

from __future__ import annotations

import threading
from dataclasses import dataclass, field
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import urlparse

from protocol_gateway.ieee2030_5.codec import encode_der_control_list
from protocol_gateway.ieee2030_5.models import DerControl


@dataclass
class Ieee2030_5HilServer:
    controls: list[DerControl] = field(default_factory=list)
    host: str = "127.0.0.1"
    port: int = 0
    status_posts: list[str] = field(default_factory=list)
    _server: ThreadingHTTPServer | None = field(default=None, init=False, repr=False)
    _thread: threading.Thread | None = field(default=None, init=False, repr=False)

    @property
    def bound_port(self) -> int:
        if self._server is None:
            raise RuntimeError("IEEE 2030.5 HIL server is not started")
        return int(self._server.server_address[1])

    @property
    def base_url(self) -> str:
        return f"http://{self.host}:{self.bound_port}"

    def replace_controls(self, controls: list[DerControl]) -> None:
        self.controls = list(controls)

    def start(self) -> None:
        server_state = self

        class Handler(BaseHTTPRequestHandler):
            def log_message(self, format: str, *args: object) -> None:  # noqa: A003
                return

            def do_GET(self) -> None:  # noqa: N802
                path = urlparse(self.path).path
                if path in {"/dcap", "/health"}:
                    self._send(200, b"ok", "text/plain")
                    return
                if path in {"/derp/1/derc", "/derc"}:
                    body = encode_der_control_list(server_state.controls).encode("utf-8")
                    self._send(200, body, "application/sep+xml")
                    return
                self._send(404, b"not found", "text/plain")

            def do_PUT(self) -> None:  # noqa: N802
                length = int(self.headers.get("Content-Length", "0"))
                payload = self.rfile.read(length).decode("utf-8")
                server_state.status_posts.append(payload)
                self._send(204, b"", "text/plain")

            def do_POST(self) -> None:  # noqa: N802
                self.do_PUT()

            def _send(self, code: int, body: bytes, content_type: str) -> None:
                self.send_response(code)
                self.send_header("Content-Type", content_type)
                self.send_header("Content-Length", str(len(body)))
                self.end_headers()
                if body:
                    self.wfile.write(body)

        self._server = ThreadingHTTPServer((self.host, self.port), Handler)
        self._thread = threading.Thread(target=self._server.serve_forever, name="ieee2030-5", daemon=True)
        self._thread.start()

    def stop(self) -> None:
        if self._server is not None:
            self._server.shutdown()
            self._server.server_close()
            self._server = None
        if self._thread is not None:
            self._thread.join(timeout=1.5)
            self._thread = None
