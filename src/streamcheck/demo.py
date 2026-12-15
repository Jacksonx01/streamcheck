"""Local throwaway streaming server for `streamcheck --demo` and tests.

Binds 127.0.0.1 on an ephemeral port, streams chunks with known delays
(including one deliberate stall), then shuts down. No external network.
"""

from __future__ import annotations

import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

# Delay before each chunk, seconds. The 1.2s gap is a deliberate stall.
DEMO_DELAYS = [0.05, 0.05, 0.05, 1.2, 0.05, 0.05]


class _Handler(BaseHTTPRequestHandler):
    protocol_version = "HTTP/1.1"

    def _stream(self) -> None:
        body_chunks = [f"data: token-{i}\n\n".encode() for i in range(len(DEMO_DELAYS))]
        self.send_response(200)
        self.send_header("Content-Type", "text/event-stream")
        self.send_header("Content-Length", str(sum(len(c) for c in body_chunks)))
        self.end_headers()
        for delay, chunk in zip(DEMO_DELAYS, body_chunks):
            time.sleep(delay)
            self.wfile.write(chunk)
            self.wfile.flush()

    do_GET = _stream
    do_POST = _stream

    def log_message(self, *args) -> None:  # keep demo output clean
        pass


class DemoServer:
    """Context manager: start the demo server, expose .url, shut down."""

    def __enter__(self) -> "DemoServer":
        self._server = ThreadingHTTPServer(("127.0.0.1", 0), _Handler)
        self._thread = threading.Thread(target=self._server.serve_forever,
                                        daemon=True)
        self._thread.start()
        port = self._server.server_address[1]
        self.url = f"http://127.0.0.1:{port}/stream"
        return self

    def __exit__(self, *exc) -> None:
        self._server.shutdown()
        self._server.server_close()
