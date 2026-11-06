"""SSH bridge boundaries and framing without SSH or an external HTTP service."""
import base64
from io import BytesIO
import json
import shlex
import sys
import unittest
import tempfile
from pathlib import Path
from unittest import mock
from urllib.error import HTTPError

from alpha_view import ssh_bridge as bridge


class Response(BytesIO):
    def __init__(self, body=b"ok", status=200, headers=None):
        super().__init__(body)
        self.code = status
        self.headers = headers or {"Content-Type": "text/plain"}


class BridgeBoundaryTests(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        setting = mock.patch.object(bridge, 'BRIDGE_TARGET', Path(temporary.name) / 'bridge_target.json')
        setting.start()
        self.addCleanup(setting.stop)

    def test_local_backend_upgrade_preserves_client_port_and_deep_link(self):
        with tempfile.TemporaryDirectory() as folder:
            target = Path(folder) / 'bridge_target.json'
            with mock.patch.object(bridge, 'BRIDGE_TARGET', target):
                self.assertEqual(bridge.preferred_port(8766), 8766)
                for port in ['8779', -1, 65536, True]:
                    target.write_text(json.dumps({'from_port': 8766, 'port': port}))
                    self.assertEqual(bridge.preferred_port(8766), 8766)
                target.write_text(json.dumps({'from_port': 8766, 'port': 8779}))
                self.assertEqual(bridge.preferred_port(8766), 8779)
                self.assertEqual(bridge.preferred_port(8768), 8768)
                opener = mock.Mock()
                opener.open.return_value = Response(b'{}')
                bridge.worker_request({'id': 1, 'path': '/api/runs/original/entities/pool.u90.hard.A.B'}, 8766, opener)
                self.assertEqual(opener.open.call_args.args[0].full_url,
                                 'http://127.0.0.1:8779/api/runs/original/entities/pool.u90.hard.A.B')

    def test_known_assets_api_and_deep_links(self):
        for path in sorted(bridge.ASSETS) + [
            "/api/runs", "/api/runs/monthly-1", "/api/runs/monthly-1/entities/pool",
            "/api/runs/monthly-1/entities/pool?max_points=1200",
            "/?run=monthly-1&entity=pool", "/index.html?run=monthly-1", "/?entity=pool",
        ]:
            with self.subTest(path=path):
                self.assertEqual(bridge.validate_path(path), path)

    def test_rejects_external_traversal_unsafe_and_unknown_routes(self):
        for path in [
            "https://evil.example/", "//evil.example/", "/\\evil.example/", "/../app.js",
            "/api/runs/%2e%2e", "/api/runs/%252e%252e", "/api/runs/a%2fb",
            "/api/runs/a%5cb", "/api/runs/a%00", "/app.js#fragment", "/api/runs/a/delete",
            "/api/runs/a/entities/p?url=https://evil.example", "/?url=https://evil.example",
            "/?run=one&run=two", "/?run=one&entity=two&foo=bar", "/?entity=../secret",
            "/api/runs?max_points=10", "/app.js?max_points=10", "/api/runs/a/entities/p?max_points=0",
            "/api/runs/a/entities/p?max_points=10001", "/api/runs/a/entities/p?max_points=1&max_points=2",
            "/api/runs/a/entities/p?max_points=%0a1", "/app.js\n", "/" + "a" * bridge.MAX_PATH,
        ]:
            with self.subTest(path=path):
                self.assertRaises(ValueError, bridge.validate_path, path)

    def test_only_local_same_origin_hosts(self):
        for headers in [{"Host": "localhost:8766"}, {"Host": "127.0.0.1:8766", "Origin": "http://127.0.0.1:8766"}]:
            self.assertTrue(bridge.local_request_allowed(headers, 8766))
        for headers in [{}, {"Host": "evil.example:8766"}, {"Host": "127.0.0.1.evil.example"},
                        {"Host": "localhost:8767"}, {"Host": "localhost:8766", "Origin": "http://evil.example"},
                        {"Host": "localhost:8766", "Origin": "null"}]:
            self.assertFalse(bridge.local_request_allowed(headers, 8766))

    def test_remote_command_quotes_paths_without_local_shell(self):
        project = "/srv/user's space/$(touch should-not-run)"
        command = bridge.ssh_command("user@host", project, 8766)
        self.assertEqual(command[-2], "user@host")
        self.assertEqual(shlex.split(command[-1]), ["env", "PYTHONPATH=" + project, "python3", "-u", "-m",
                                                   "alpha_view.ssh_bridge", "--worker", "--remote-port", "8766"])
        for host in ["-oProxyCommand=bad", "host\nother", "host name"]:
            self.assertRaises(ValueError, bridge.ssh_command, host, project, 8766)
        self.assertRaises(ValueError, bridge.ssh_command, "host", "relative/path", 8766)

    def test_worker_binary_body_and_header_allowlist(self):
        payload = "метрики".encode() + b"\x00\xff"
        opener = mock.Mock()
        opener.open.return_value = Response(payload, headers={"Content-Type": "application/octet-stream", "Cache-Control": "no-store",
                                                            "Content-Security-Policy": "default-src 'self'", "Set-Cookie": "secret", "Location": "https://evil.example"})
        frame = bridge.worker_request({"id": 7, "path": "/api/runs"}, 8766, opener)
        status, body, mime, headers = bridge.decode_frame(frame, 7)
        self.assertEqual((status, body, mime), (200, payload, "application/octet-stream"))
        self.assertEqual(set(headers), {"cache-control", "content-security-policy"})
        request = opener.open.call_args.args[0]
        self.assertEqual(request.full_url, "http://127.0.0.1:8766/api/runs")
        self.assertEqual(request.get_method(), "GET")

    def test_worker_rejects_bad_path_before_fetch(self):
        opener = mock.Mock()
        for request in [{"id": 1, "path": "//evil.example/"}, {"id": True, "path": "/"}, ["bad"]]:
            self.assertEqual(bridge.worker_request(request, 8766, opener)["status"], 400)
        opener.open.assert_not_called()

    def test_worker_does_not_follow_redirects(self):
        handler = bridge.NoRedirect()
        self.assertIsNone(handler.redirect_request(None, None, 302, "Found", {}, "https://evil.example/"))
        opener = mock.Mock()
        opener.open.side_effect = HTTPError("http://127.0.0.1:8766/", 302, "Found", {"Location": "https://evil.example"}, BytesIO(b""))
        frame = bridge.worker_request({"id": 1, "path": "/"}, 8766, opener)
        self.assertEqual(frame["status"], 502)
        self.assertIn(b"redirects", base64.b64decode(frame["body"]))
        self.assertEqual(opener.open.call_count, 1)

    def test_worker_preserves_http_error_status_and_body(self):
        opener = mock.Mock()
        opener.open.side_effect = HTTPError("http://127.0.0.1:8766/api/runs/missing", 404, "Missing", {"Content-Type": "application/json"}, BytesIO(b'{"error":"missing"}'))
        frame = bridge.worker_request({"id": 1, "path": "/api/runs/missing"}, 8766, opener)
        self.assertEqual(bridge.decode_frame(frame, 1)[:2], (404, b'{"error":"missing"}'))

    def test_worker_rejects_oversize_bodies_and_header_injection(self):
        opener = mock.Mock()
        for body, headers in [(b"x" * 33, {"Content-Type": "text/plain"}),
                              (b"small", {"Content-Length": "33"}),
                              (b"small", {"Content-Type": "text/plain\r\nSet-Cookie: bad"}),
                              (b"small", {"Cache-Control": "no-store\r\nSet-Cookie: bad"})]:
            opener.open.return_value = Response(body, headers=headers)
            with mock.patch.object(bridge, "MAX_BODY", 32):
                # Error frames also need room for the human-readable explanation.
                with mock.patch.object(bridge, "error_frame", return_value={"status": 502}):
                    self.assertEqual(bridge.worker_request({"id": 1, "path": "/"}, 8766, opener)["status"], 502)

    def test_worker_framing_and_invalid_json(self):
        stdin = BytesIO(b'not-json\n{"id":1,"path":"/"}\n')
        stdout = BytesIO()
        with mock.patch.object(bridge, "worker_request", return_value=bridge.response_frame(1, 200, b"\x00\xff")):
            bridge.worker(8766, stdin, stdout)
        frames = [json.loads(line) for line in stdout.getvalue().splitlines()]
        self.assertEqual(frames[0]["status"], 400)
        self.assertEqual(bridge.decode_frame(frames[1], 1)[1], b"\x00\xff")

    def test_worker_stops_on_oversized_or_truncated_frame(self):
        for raw in [b"x" * (bridge.MAX_REQUEST + 1) + b'\n{"id":1,"path":"/"}\n', b'{"id":1}']:
            stdout = BytesIO()
            with mock.patch.object(bridge, "worker_request") as fetch:
                bridge.worker(8766, BytesIO(raw), stdout)
            fetch.assert_not_called()
            self.assertEqual(len(stdout.getvalue().splitlines()), 1)
            self.assertEqual(json.loads(stdout.getvalue())["status"], 400)

    def test_response_validation(self):
        good = bridge.response_frame(1, 200, b"data")
        for updates in [{"id": 2}, {"id": True}, {"status": 999}, {"body": "%%%"},
                        {"content_type": "text/plain\r\nBad: x"}, {"headers": {"etag": "bad\nheader"}}]:
            self.assertRaises(ValueError, bridge.decode_frame, {**good, **updates}, 1)


class SSHChannelTests(unittest.TestCase):
    def channel(self, program, timeout=2):
        channel = bridge.SSHChannel("host", "/srv/app", 8766, timeout=timeout)
        # Exercise actual pipes/select/framing with a local stdlib worker;
        # no SSH connection, shell, network or external dependency is involved.
        channel.command = [sys.executable, "-u", "-c", program]
        self.addCleanup(channel.close)
        return channel

    def test_persistent_channel_supports_sequential_binary_responses(self):
        channel = self.channel("import sys,json,base64\nfor line in sys.stdin:\n r=json.loads(line); print(json.dumps(dict(id=r['id'],status=200,body=base64.b64encode(b'\\x00\\xff').decode(),content_type='application/octet-stream',headers={})),flush=True)")
        self.assertEqual(channel.request("/")[1], b"\x00\xff")
        pid = channel.process.pid
        self.assertEqual(channel.request("/api/runs")[1], b"\x00\xff")
        self.assertEqual(channel.process.pid, pid)

    def test_timeout_disconnects_and_next_request_reconnects(self):
        channel = self.channel("import time; time.sleep(10)", timeout=0.1)
        with self.assertRaisesRegex(OSError, "timed out"):
            channel.request("/")
        self.assertIsNone(channel.process)
        channel.command = [sys.executable, "-u", "-c", "import sys,json\nfor line in sys.stdin:\n r=json.loads(line); print(json.dumps(dict(id=r['id'],status=200,body='',content_type='text/plain',headers={})),flush=True)"]
        channel.timeout = 2
        self.assertEqual(channel.request("/")[:2], (200, b""))

    def test_unexpected_ssh_banner_is_not_rendered_as_page(self):
        channel = self.channel("print('unexpected banner', flush=True)")
        self.assertRaises(OSError, channel.request, "/")
        self.assertIsNone(channel.process)


if __name__ == "__main__":
    unittest.main()
