"""Portable tests for the supervisor's local readiness checks.

Windows Job Object and process cleanup need actual Windows acceptance tests.
Run: python -m unittest discover -s tools/desktop/tests -v
"""
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import importlib.util
from pathlib import Path
import threading
import unittest

path = Path(__file__).resolve().parents[1] / "supervise-local.py"
spec = importlib.util.spec_from_file_location("desktop_supervisor", path)
supervisor = importlib.util.module_from_spec(spec)
spec.loader.exec_module(supervisor)


class Handler(BaseHTTPRequestHandler):
    def do_GET(self):
        if self.path == "/redirect":
            self.send_response(302)
            self.send_header("Location", "/ready")
            self.end_headers()
            return
        status, content_type, data = {
            "/ready": (200, "application/json", b'{"status":"ready"}'),
            "/html": (200, "text/html", b"hello"),
            "/invalid": (200, "application/json", b"{broken"),
            "/unready": (503, "application/json", b'{"status":"unready"}'),
        }.get(self.path, (404, "text/plain", b"missing"))
        self.send_response(status)
        self.send_header("Content-Type", content_type)
        self.end_headers()
        self.wfile.write(data)

    def log_message(self, *_args):
        pass


class ReadinessTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.server = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
        cls.thread = threading.Thread(target=cls.server.serve_forever, daemon=True)
        cls.thread.start()
        cls.url = f"http://127.0.0.1:{cls.server.server_port}"

    @classmethod
    def tearDownClass(cls):
        cls.server.shutdown()
        cls.server.server_close()
        cls.thread.join()

    def test_json_success(self):
        self.assertTrue(supervisor.json_ready(self.url + "/ready"))

    def test_rejects_non_ready_responses(self):
        for route in ("/html", "/invalid", "/unready", "/redirect", "/missing"):
            with self.subTest(route=route):
                self.assertFalse(supervisor.json_ready(self.url + route))


if __name__ == "__main__":
    unittest.main()
