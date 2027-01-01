"""A small HTTP client that keeps its connection, as browsers and apps do, and times each answer."""

import http.client
import json
import socket
import time
import urllib.parse


class Answer:
    def __init__(self, status, body, headers, seconds):
        self.status, self.body, self.headers, self.seconds = status, body, headers, seconds

    def json(self):
        return json.loads(self.body)


class HttpError(RuntimeError):
    def __init__(self, method, path, answer):
        super().__init__(f"{method} {path[:140]} answered {answer.status}: {answer.body[:300].decode(errors='replace')}")
        self.answer = answer


class Http:
    def __init__(self, host, port, headers=None):
        self.host, self.port, self.headers = host, port, dict(headers or {})
        self._connection = None

    def another(self):
        """A client of the same server and account, on a connection of its own."""
        return Http(self.host, self.port, self.headers)

    def request(self, method, path, body=None, headers=None, timeout=60):
        """One request and its whole answer, whatever its status."""
        if path.startswith("http"):
            url = urllib.parse.urlsplit(path)
            path = url.path + (f"?{url.query}" if url.query else "")
        path = path.replace(" ", "%20")
        sent = {**self.headers, **(headers or {})}
        if body is not None and not isinstance(body, bytes):
            body = json.dumps(body).encode()
            sent["Content-Type"] = "application/json"
        while True:
            reused = self._connection is not None
            if not reused:
                self._connection = http.client.HTTPConnection(self.host, self.port, timeout=timeout)
            elif self._connection.sock:
                self._connection.sock.settimeout(timeout)
            started = time.perf_counter()
            try:
                self._connection.request(method, path, body, sent)
                response = self._connection.getresponse()
                data = response.read()
                return Answer(response.status, data, response.headers, time.perf_counter() - started)
            except (http.client.RemoteDisconnected, ConnectionResetError, BrokenPipeError):
                # A server may close a connection that rested: one more try, on a new one.
                self._connection = None
                if not reused:
                    raise
            except (OSError, http.client.HTTPException):
                self._connection = None
                raise

    def ask(self, method, path, body=None, **options):
        """One request that has to go well: its JSON, or its bytes where it isn't JSON."""
        answer = self.request(method, path, body, **options)
        if answer.status >= 300:
            raise HttpError(method, path, answer)
        return answer.json() if answer.body[:1] in (b"{", b"[") else answer.body

    def get(self, path, **options):
        return self.ask("GET", path, **options)

    def post(self, path, body=None, **options):
        return self.ask("POST", path, body, **options)

    def put(self, path, body=None, **options):
        return self.ask("PUT", path, body, **options)


def name_server():
    with open("/etc/resolv.conf") as file:
        return next(line.split()[1] for line in file if line.startswith("nameserver")), 53


def address(host, wait=0.05, server=None):
    """The address Docker gave the container of that name, or `None` while it has none.

    Asked of Docker directly: the system's own lookup waits for seconds on a name that isn't there yet, and
    would miss a server that starts faster than that."""
    question = b"".join(bytes([len(part)]) + part.encode() for part in host.split(".")) + b"\0\0\1\0\1"
    with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as asking:
        asking.settimeout(wait)
        try:
            asking.sendto(b"\x6d\x73\1\0\0\1\0\0\0\0\0\0" + question, server or name_server())
            said = asking.recv(512)
        except OSError:
            return None
    return first_address(said)


def first_address(said):
    """The first IPv4 address in a name server's answer."""

    def after_name(at):
        while said[at]:
            if said[at] >= 0xC0:  # A pointer to where the rest of the name was written before.
                return at + 2
            at += 1 + said[at]
        return at + 1

    try:
        at = after_name(12) + 4
        for _ in range(int.from_bytes(said[6:8])):
            at = after_name(at)
            kind, length = int.from_bytes(said[at:at + 2]), int.from_bytes(said[at + 8:at + 10])
            if kind == 1 and length == 4:
                return socket.inet_ntoa(said[at + 10:at + 14])
            at += 10 + length
    except (IndexError, OSError):
        pass
    return None
