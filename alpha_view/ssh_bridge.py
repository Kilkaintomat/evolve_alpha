"""Read-only browser access over SSH exec when a gateway blocks port forwarding.

The dashboard and database stay on the server. This helper relays only Alpha
View GET requests through one persistent SSH process; it is not a general proxy.
"""
from __future__ import annotations

import argparse
import base64
import binascii
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from http.client import HTTPException
import json
import os
from pathlib import Path
import re
import select
import shlex
import subprocess
import sys
import threading
import time
from urllib.error import HTTPError
from urllib.parse import parse_qs, unquote, urlsplit
from urllib.request import HTTPRedirectHandler, ProxyHandler, Request, build_opener

MAX_PATH = 4096
MAX_BODY = 16 * 1024 * 1024
MAX_FRAME = ((MAX_BODY + 2) // 3) * 4 + 32768
MAX_REQUEST = MAX_PATH * 2 + 1024
TIMEOUT = 30.0
ASSETS = {"/", "/index.html", "/app.js", "/styles.css", "/static/app.js", "/static/styles.css"}
IDENTIFIER = re.compile(r"[A-Za-z0-9][A-Za-z0-9_.-]{0,159}\Z")
SAFE_HEADERS = {"cache-control", "content-security-policy", "x-content-type-options",
                "referrer-policy", "etag", "last-modified"}
BRIDGE_TARGET = Path(__file__).resolve().parents[1] / '.alpha_view/viewers/bridge_target.json'


def preferred_port(remote_port):
    """An operator can upgrade the backend while retaining the user's SSH port.

    This is a local deployment setting, not a request parameter. Old listeners
    and the selected run stay unchanged; the destination is always loopback.
    """
    try:
        target = json.loads(BRIDGE_TARGET.read_text())
        port = target['port']
        if target.get('from_port') == remote_port and type(port) is int and 1 <= port <= 65535:
            return port
    except (OSError, ValueError, KeyError, TypeError):
        pass
    return remote_port


def validate_path(path):
    if not isinstance(path, str) or not path or len(path) > MAX_PATH:
        raise ValueError("Invalid request path")
    if not path.startswith("/") or path.startswith("//") or "\\" in path:
        raise ValueError("Only local Alpha View paths are allowed")
    if any(ord(c) < 33 or ord(c) > 126 for c in path):
        raise ValueError("Request path must be an encoded ASCII URL")
    url = urlsplit(path)
    if url.scheme or url.netloc or url.fragment:
        raise ValueError("External URLs and fragments are not allowed")
    parts = [unquote(p, errors="strict") for p in url.path.split("/")[1:]]
    if any(p in {".", ".."} or any(c in p for c in "/\\%") or
           any(ord(c) < 32 or ord(c) == 127 for c in p) for p in parts):
        raise ValueError("Invalid path component")
    is_api = (parts == ["api", "runs"] or
              len(parts) == 3 and parts[:2] == ["api", "runs"] and IDENTIFIER.fullmatch(parts[2]) or
              len(parts) == 5 and parts[:2] == ["api", "runs"] and
              IDENTIFIER.fullmatch(parts[2]) and parts[3] == "entities" and IDENTIFIER.fullmatch(parts[4]))
    if url.path not in ASSETS and not is_api:
        raise ValueError("Unknown Alpha View endpoint")
    if url.query:
        query = parse_qs(url.query, keep_blank_values=True, strict_parsing=True, max_num_fields=2)
        if url.path in {"/", "/index.html"}:
            if not set(query).issubset({"run", "entity"}) or any(len(values) != 1 or not IDENTIFIER.fullmatch(values[0]) for values in query.values()):
                raise ValueError("Invalid dashboard deep link")
        else:
            values = query.get("max_points", [])
            if not is_api or len(parts) != 5 or set(query) != {"max_points"} or len(values) != 1 or not re.fullmatch(r"[0-9]{1,5}", values[0]) or not 1 <= int(values[0]) <= 10000:
                raise ValueError("Only entity max_points=1..10000 is supported")
    return path


def safe_headers(headers):
    result = {}
    for key, value in headers.items():
        if not isinstance(key, str) or not isinstance(value, str):
            raise ValueError("Invalid response header")
        key = key.lower()
        if key not in SAFE_HEADERS:
            continue
        if len(value) > 4096 or any(ord(c) < 32 or ord(c) > 126 for c in value):
            raise ValueError("Invalid response header")
        result[key] = value
    return result


def response_frame(request_id, status, body, content_type="application/json; charset=utf-8", headers=None):
    if len(body) > MAX_BODY:
        raise ValueError("Response exceeds 16 MiB limit")
    if not isinstance(content_type, str) or len(content_type) > 256 or any(ord(c) < 32 or ord(c) > 126 for c in content_type):
        raise ValueError("Invalid content type")
    return {"id": request_id, "status": status, "body": base64.b64encode(body).decode("ascii"),
            "content_type": content_type, "headers": safe_headers(headers or {})}


def error_frame(request_id, message, status=502):
    return response_frame(request_id, status, json.dumps({"error": message}).encode("utf-8"))


class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None


def worker_request(request, remote_port, opener=None):
    """Fetch only the fixed loopback service. Never follow redirects or proxies."""
    request_id = request.get("id") if isinstance(request, dict) else None
    if type(request_id) is not int or request_id < 0:
        return error_frame(None, "Invalid request id", 400)
    try:
        path = validate_path(request.get("path"))
    except (ValueError, UnicodeError):
        return error_frame(request_id, "Invalid Alpha View path", 400)
    opener = opener or build_opener(ProxyHandler({}), NoRedirect())
    try:
        try:
            response = opener.open(Request(f"http://127.0.0.1:{preferred_port(remote_port)}{path}",
                                           headers={"Accept": "*/*", "Accept-Encoding": "identity"}), timeout=TIMEOUT - 5)
        except HTTPError as exc:
            response = exc
        with response:
            status = response.code
            if 300 <= status < 400:
                return error_frame(request_id, "Dashboard redirects are not supported")
            length = response.headers.get("Content-Length")
            if length is not None and (not length.isdigit() or int(length) > MAX_BODY):
                return error_frame(request_id, "Dashboard response exceeds size limit")
            body = response.read(MAX_BODY + 1)
            return response_frame(request_id, status, body, response.headers.get("Content-Type", "application/octet-stream"), dict(response.headers))
    except (OSError, ValueError, HTTPException):
        return error_frame(request_id, "Cannot read dashboard on server loopback port; check the alpha-view service")


def worker(remote_port, stdin=None, stdout=None):
    stdin = stdin if stdin is not None else sys.stdin.buffer
    stdout = stdout if stdout is not None else sys.stdout.buffer
    opener = build_opener(ProxyHandler({}), NoRedirect())
    while True:
        line = stdin.readline(MAX_REQUEST + 1)
        if not line:
            return
        if len(line) > MAX_REQUEST or not line.endswith(b"\n"):
            # Exit on a broken frame, so remaining bytes cannot become a request.
            frame = error_frame(None, "Request frame exceeds limit or is incomplete", 400)
            stdout.write(json.dumps(frame).encode("ascii") + b"\n")
            stdout.flush()
            return
        try:
            request = json.loads(line)
        except (ValueError, UnicodeError):
            frame = error_frame(None, "Invalid JSON frame", 400)
        else:
            frame = worker_request(request, remote_port, opener)
        stdout.write(json.dumps(frame, ensure_ascii=True).encode("ascii") + b"\n")
        stdout.flush()


def ssh_command(host, remote_project, remote_port):
    if not host or host.startswith("-") or any(c.isspace() or ord(c) < 32 for c in host):
        raise ValueError("Invalid SSH host")
    if not remote_project.startswith("/") or "\x00" in remote_project or "\n" in remote_project:
        raise ValueError("remote-project must be an absolute server path")
    command = shlex.join(["env", "PYTHONPATH=" + remote_project, "python3", "-u", "-m",
                          "alpha_view.ssh_bridge", "--worker", "--remote-port", str(remote_port)])
    return ["ssh", "-T", "-o", "BatchMode=yes", "-o", "ConnectTimeout=15", "-o",
            "ServerAliveInterval=30", "-o", "ServerAliveCountMax=2", host, command]


def decode_frame(frame, request_id):
    if not isinstance(frame, dict) or type(frame.get("id")) is not int or frame["id"] != request_id:
        raise ValueError("SSH response id mismatch")
    status = frame.get("status")
    if type(status) is not int or not 200 <= status <= 599:
        raise ValueError("Invalid HTTP status")
    try:
        body = base64.b64decode(frame["body"], validate=True)
    except (KeyError, TypeError, ValueError, binascii.Error) as exc:
        raise ValueError("Invalid response body") from exc
    validated = response_frame(request_id, status, body, frame.get("content_type"), frame.get("headers"))
    return status, body, validated["content_type"], validated["headers"]


class SSHChannel:
    def __init__(self, host, remote_project, remote_port, timeout=TIMEOUT):
        self.command = ssh_command(host, remote_project, remote_port)
        self.timeout = timeout
        self.lock = threading.Lock()
        self.process = None
        self.sequence = 0
        self.closed = False

    def _disconnect(self):
        process, self.process = self.process, None
        if process is None:
            return
        if process.poll() is None:
            process.terminate()
            try:
                process.wait(timeout=2)
            except subprocess.TimeoutExpired:
                process.kill()
                process.wait(timeout=2)
        process.stdin.close()
        process.stdout.close()

    def close(self):
        with self.lock:
            self.closed = True
            self._disconnect()

    def request(self, path):
        validate_path(path)
        if not self.lock.acquire(timeout=self.timeout):
            raise OSError("SSH channel is busy; retry shortly")
        try:
            if self.closed:
                raise OSError("SSH bridge has stopped")
            if self.process is None or self.process.poll() is not None:
                self._disconnect()
                self.process = subprocess.Popen(self.command, stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                                                stderr=None, bufsize=0)
                os.set_blocking(self.process.stdin.fileno(), False)
                os.set_blocking(self.process.stdout.fileno(), False)
            self.sequence += 1
            line = json.dumps({"id": self.sequence, "path": path}).encode("ascii") + b"\n"
            deadline = time.monotonic() + self.timeout
            write_fd, read_fd = self.process.stdin.fileno(), self.process.stdout.fileno()
            while line:
                remaining = deadline - time.monotonic()
                if remaining <= 0 or not select.select([], [write_fd], [], remaining)[1]:
                    raise TimeoutError("SSH request timed out")
                try:
                    line = line[os.write(write_fd, line):]
                except BlockingIOError:
                    continue
            data = bytearray()
            while True:
                remaining = deadline - time.monotonic()
                if remaining <= 0 or not select.select([read_fd], [], [], remaining)[0]:
                    raise TimeoutError("SSH response timed out")
                try:
                    chunk = os.read(read_fd, 65536)
                except BlockingIOError:
                    continue
                if not chunk:
                    raise OSError("SSH worker closed the connection; check SSH access and remote source path")
                data.extend(chunk)
                if len(data) > MAX_FRAME:
                    raise ValueError("SSH response exceeds frame limit")
                if b"\n" in chunk:
                    if not data.endswith(b"\n") or data.count(b"\n") != 1:
                        raise ValueError("Invalid SSH response framing")
                    return decode_frame(json.loads(data), self.sequence)
        except (OSError, ValueError, TypeError, AttributeError) as exc:
            self._disconnect()
            raise OSError(str(exc) or "SSH bridge request failed") from exc
        finally:
            self.lock.release()


def local_request_allowed(headers, port):
    host = headers.get("Host", "").lower()
    allowed = {"127.0.0.1", "localhost", f"127.0.0.1:{port}", f"localhost:{port}"}
    if host not in allowed:
        return False
    origin = headers.get("Origin")
    return origin is None or origin.lower() == "http://" + host


def make_server(channel, port):
    class Handler(BaseHTTPRequestHandler):
        def log_message(self, fmt, *args):
            pass

        def send(self, status, body, content_type="application/json; charset=utf-8", headers=None):
            self.send_response(status)
            self.send_header("Content-Type", content_type)
            self.send_header("Content-Length", str(len(body)))
            forwarded = safe_headers(headers or {})
            for key, value in {"cache-control": "no-store", "x-content-type-options": "nosniff",
                               "referrer-policy": "no-referrer", **forwarded}.items():
                self.send_header(key, value)
            self.end_headers()
            try:
                self.wfile.write(body)
            except (BrokenPipeError, ConnectionResetError):
                pass

        def do_GET(self):
            if not local_request_allowed(self.headers, self.server.server_port):
                self.send(403, b'{"error":"Local same-origin access required"}')
                return
            if self.path == "/favicon.ico":
                self.send(204, b"")
                return
            try:
                validate_path(self.path)
            except (ValueError, UnicodeError):
                self.send(400, b'{"error":"Invalid Alpha View path"}')
                return
            try:
                self.send(*channel.request(self.path))
            except OSError as exc:
                self.send(502, json.dumps({"error": str(exc)}).encode("utf-8"))

        def do_POST(self):
            self.send(405, b'{"error":"Read-only bridge: GET only"}')

        do_PUT = do_PATCH = do_DELETE = do_OPTIONS = do_HEAD = do_CONNECT = do_TRACE = do_POST

    server = ThreadingHTTPServer(("127.0.0.1", port), Handler)
    server.daemon_threads = True
    return server


def port_number(value):
    try:
        number = int(value)
    except ValueError as exc:
        raise argparse.ArgumentTypeError("Port must be an integer") from exc
    if not 1 <= number <= 65535:
        raise argparse.ArgumentTypeError("Port must be 1..65535")
    return number


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--worker", action="store_true", help=argparse.SUPPRESS)
    parser.add_argument("--host", default="airi-ecs")
    parser.add_argument("--local-port", type=port_number, default=8766)
    parser.add_argument("--remote-port", type=port_number, default=8766)
    parser.add_argument("--remote-project", default="/home/pam-rakhmankin/evolve_alpha")
    parser.add_argument("--open", action="store_true", help="Open the local dashboard in your browser")
    parser.add_argument("--strict-port", action="store_true", help="Fail if the local port is occupied")
    args = parser.parse_args(argv)
    if args.worker:
        worker(args.remote_port)
        return
    channel = SSHChannel(args.host, args.remote_project, args.remote_port)
    from .ports import bind_available
    server = bind_available(lambda port: make_server(channel, port), args.local_port, strict=args.strict_port)
    print(f"Alpha View via SSH: http://127.0.0.1:{server.server_port}/", flush=True)
    if args.open:
        import webbrowser
        webbrowser.open(f"http://127.0.0.1:{server.server_port}/")
    try:
        server.serve_forever(poll_interval=0.25)
    except KeyboardInterrupt:
        pass
    finally:
        server.server_close()
        channel.close()


if __name__ == "__main__":
    main()
