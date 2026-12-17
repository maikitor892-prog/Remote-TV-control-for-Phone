"""Loopback-only ECP simulator. Never loaded by the production entry point."""

import contextlib
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer


class TV(BaseHTTPRequestHandler):
    def log_message(self, *a):
        pass

    def reply(self, body):
        self.send_response(self.server.code)
        self.end_headers()
        self.wfile.write(body.encode())

    def do_GET(self):
        if self.path == "/query/device-info":
            self.reply(
                "<device-info><model-name>Sim TV</model-name><is-tv>true</is-tv><serial-number>SIM</serial-number><power-mode>PowerOn</power-mode></device-info>"
            )
        elif self.path == "/query/apps":
            self.reply(
                '<apps><app id="42">YouTube</app><app id="tvinput.hdmi2">HDMI</app></apps>'
            )
        else:
            self.send_error(404)

    def do_POST(self):
        self.server.calls.append(self.path)
        self.reply("")


@contextlib.contextmanager
def simulator():
    with ThreadingHTTPServer(("127.0.0.1", 0), TV) as http:
        http.calls = []
        http.code = 200
        worker = threading.Thread(target=http.serve_forever, daemon=True)
        worker.start()
        try:
            yield http
        finally:
            http.shutdown()
            worker.join()
