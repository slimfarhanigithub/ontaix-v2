"""Count only stream lengths on fixed loopback ports in the isolated profile trial."""

from __future__ import annotations

import errno
import selectors
import socket
import socketserver
import threading
from collections.abc import Iterator
from contextlib import ExitStack, contextmanager

HOST = "127.0.0.1"
PORTS = {15432: ("erp", 5432), 13306: ("wms", 3306)}


class Streams:
    def __init__(self) -> None:
        self.lock = threading.Condition()
        self.active = 0
        # Bytes arriving from JDBC and the source, bytes in unsuccessful writes,
        # read resets and accepted connections. Never retain stream contents.
        self.totals = {db: [0] * 5 for db, _ in PORTS.values()}
        self.errors = 0

    def snapshot(self, timeout: float = 5) -> dict[str, list[int]]:
        with self.lock:
            if not self.lock.wait_for(lambda: self.active == 0, timeout=timeout) or self.errors:
                raise ValueError("The transfer meter lost a connection.")
            return {k: v.copy() for k, v in self.totals.items()}

    def forward(self, db: str, client: socket.socket, backend: socket.socket) -> None:
        with selectors.DefaultSelector() as selector:
            selector.register(client, selectors.EVENT_READ, (backend, 0))
            selector.register(backend, selectors.EVENT_READ, (client, 1))
            while selector.get_map():
                selected = selector.select(timeout=80)
                if not selected:
                    raise TimeoutError("The trial connection was idle.")
                for key, _ in selected:
                    target, direction = key.data
                    source = key.fileobj
                    assert isinstance(source, socket.socket)
                    try:
                        block = source.recv(65536)
                    except ConnectionResetError:
                        with self.lock:
                            self.totals[db][3] += 1
                        block = b""
                    if block:
                        with self.lock:
                            self.totals[db][direction] += len(block)
                        try:
                            target.sendall(block)
                        except OSError as exc:
                            if exc.errno not in (errno.EPIPE, errno.ECONNRESET, errno.ENOTCONN, 10058, 10054):
                                raise
                            with self.lock:
                                self.totals[db][2] += len(block)
                    else:
                        selector.unregister(source)
                        try:
                            target.shutdown(socket.SHUT_WR)
                        except OSError as exc:
                            if exc.errno not in (errno.ENOTCONN, errno.ECONNRESET, 10057, 10054):
                                raise


@contextmanager
def meter() -> Iterator[Streams]:
    streams = Streams()

    class Relay(socketserver.BaseRequestHandler):
        def handle(self) -> None:
            db, port = PORTS[self.request.getsockname()[1]]
            with streams.lock:
                streams.active += 1
                streams.totals[db][4] += 1
            try:
                with socket.create_connection((HOST, port), timeout=30) as backend:
                    for side in (backend, self.request):
                        side.setsockopt(socket.IPPROTO_TCP, socket.TCP_NODELAY, 1)
                        side.settimeout(30)
                    streams.forward(db, self.request, backend)
            except Exception:
                with streams.lock:
                    streams.errors += 1
            finally:
                with streams.lock:
                    streams.active -= 1
                    streams.lock.notify_all()

    class Loopback(socketserver.ThreadingTCPServer):
        allow_reuse_address = True
        daemon_threads = True
        request_queue_size = 32

    with ExitStack() as stack:
        for inlet in PORTS:
            server = stack.enter_context(Loopback((HOST, inlet), Relay))
            threading.Thread(target=server.serve_forever, daemon=True).start()
            stack.callback(server.shutdown)
        yield streams
