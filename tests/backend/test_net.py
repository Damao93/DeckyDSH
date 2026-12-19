"""Redirects must never carry API credentials to another origin."""
import http.server
import threading
import unittest
import urllib.request

import net


HEADERS = {
    "Authorization": "Bearer sk-secret",
    "x-api-key": "anthropic-secret",
    "x-goog-api-key": "google-secret",
    "X-Test": "kept",
}


class _Handler(http.server.BaseHTTPRequestHandler):
    def do_GET(self):
        if self.path == "/to-same":
            self._redirect(f"http://127.0.0.1:{self.server.server_address[1]}/target")
        elif self.path == "/to-other":
            self._redirect(self.server.other_url)
        else:
            self.server.seen.append(dict(self.headers))
            body = b"ok"
            self.send_response(200)
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)

    def _redirect(self, location):
        self.send_response(302)
        self.send_header("Location", location)
        self.send_header("Content-Length", "0")
        self.end_headers()

    def log_message(self, format, *args):
        pass


class RedirectHeaderTest(unittest.TestCase):
    def setUp(self):
        self.other = self._serve()
        self.redirector = self._serve()
        self.redirector.other_url = f"http://127.0.0.1:{self.other.server_address[1]}/target"

    def _serve(self):
        server = http.server.ThreadingHTTPServer(("127.0.0.1", 0), _Handler)
        server.seen = []
        thread = threading.Thread(target=server.serve_forever, daemon=True)
        thread.start()
        self.addCleanup(self._stop, server, thread)
        return server

    @staticmethod
    def _stop(server, thread):
        server.shutdown()
        server.server_close()
        thread.join(timeout=2)

    def _fetch(self, server, path):
        request = urllib.request.Request(
            f"http://127.0.0.1:{server.server_address[1]}{path}", headers=HEADERS)
        with net.open_url(request, timeout=5) as response:
            self.assertEqual(response.status, 200)
            response.read()

    @staticmethod
    def _seen(server):
        return {name.lower(): value for name, value in server.seen[-1].items()}

    def test_a_cross_origin_redirect_drops_credential_headers(self):
        self._fetch(self.redirector, "/to-other")
        seen = self._seen(self.other)
        for name in ("authorization", "x-api-key", "x-goog-api-key"):
            self.assertNotIn(name, seen)
        self.assertEqual(seen["x-test"], "kept")

    def test_a_same_origin_redirect_keeps_credential_headers(self):
        self._fetch(self.redirector, "/to-same")
        seen = self._seen(self.redirector)
        self.assertEqual(seen["authorization"], "Bearer sk-secret")
        self.assertEqual(seen["x-api-key"], "anthropic-secret")
        self.assertEqual(seen["x-goog-api-key"], "google-secret")
        self.assertEqual(seen["x-test"], "kept")

    def test_origin_comparison_covers_scheme_host_and_default_ports(self):
        self.assertTrue(net._same_origin("https://api.test/v1", "https://api.test:443/other"))
        self.assertTrue(net._same_origin("http://api.test/v1", "http://api.test:80/other"))
        self.assertFalse(net._same_origin("https://api.test/v1", "http://api.test/v1"))
        self.assertFalse(net._same_origin("https://api.test/v1", "https://other.test/v1"))
        self.assertFalse(net._same_origin("https://api.test/v1", "https://api.test:444/v1"))


if __name__ == "__main__":
    unittest.main()
