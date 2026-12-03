# SecurePay Sentinel
# Web UI server
#
# Run:  python app.py            then open http://127.0.0.1:8000
#       python app.py --port 9000 --no-browser
#
# Serves static/index.html and a small JSON API backed by modules/web_api.py.
# Standard library only. The command-line app (main.py) works as before.

import argparse
import json
import os
import threading
import webbrowser
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

from modules import web_api
from utils.file_handler import initialize_json_files


HOST = "127.0.0.1"
DEFAULT_PORT = 8000
INDEX = os.path.join(
    os.path.dirname(os.path.abspath(__file__)), "static", "index.html"
)

# JSON files are read, changed and written whole, so handle one request at a time
LOCK = threading.Lock()


class Handler(BaseHTTPRequestHandler):

    def _send(self, code, body, content_type="application/json"):
        data = body if isinstance(body, bytes) else json.dumps(body).encode()
        self.send_response(code)
        self.send_header("Content-Type", content_type + "; charset=utf-8")
        self.send_header("Content-Length", str(len(data)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(data)

    def _run(self, action):
        """Run an API action under the lock and send its result or error."""

        with LOCK:
            try:
                self._send(200, action())
            except web_api.ApiError as error:
                self._send(error.status, {"error": error.message})

    def do_GET(self):
        path = self.path.split("?", 1)[0]

        if path in ("/", "/index.html"):
            try:
                with open(INDEX, "rb") as file:
                    self._send(200, file.read(), "text/html")
            except OSError:
                self._send(500, {"error": "static/index.html is missing."})

        elif path == "/api/state":
            self._run(web_api.get_state)

        else:
            self._send(404, {"error": "Not found"})

    def do_POST(self):
        path = self.path.split("?", 1)[0]
        length = int(self.headers.get("Content-Length") or 0)

        try:
            payload = json.loads(self.rfile.read(length) or b"{}")
        except json.JSONDecodeError:
            return self._send(400, {"error": "Invalid request."})

        if not isinstance(payload, dict):
            return self._send(400, {"error": "Invalid request."})

        if path in ("/api/txn", "/api/log"):
            kind = path[5:]
            self._run(lambda: {
                "result": web_api.submit(kind, payload),
                "state": web_api.get_state()
            })

        elif path in ("/api/preview/txn", "/api/preview/log"):
            kind = path.rsplit("/", 1)[1]
            self._run(lambda: web_api.preview(kind, payload))

        elif path == "/api/customer":
            self._run(lambda: {
                "customer_id": web_api.register_customer(
                    payload.get("customer_id")
                ),
                "state": web_api.get_state()
            })

        elif path == "/api/sample":
            self._run(lambda: {
                "processed": web_api.load_sample(),
                "state": web_api.get_state()
            })

        else:
            self._send(404, {"error": "Not found"})

    def log_message(self, *args):
        pass


def main():
    parser = argparse.ArgumentParser(description="SecurePay Sentinel web UI")
    parser.add_argument("--port", type=int, default=DEFAULT_PORT)
    parser.add_argument(
        "--no-browser", action="store_true",
        help="do not open a browser window automatically"
    )
    args = parser.parse_args()

    initialize_json_files()

    server = ThreadingHTTPServer((HOST, args.port), Handler)
    url = f"http://{HOST}:{args.port}"
    print(f"SecurePay Sentinel UI running at {url}  (Ctrl+C to stop)")

    if not args.no_browser:
        threading.Timer(0.6, lambda: webbrowser.open(url)).start()

    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\nStopped.")
    finally:
        server.server_close()


if __name__ == "__main__":
    main()
