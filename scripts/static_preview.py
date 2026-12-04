"""Serve the static export locally with room for parallel browser connections.

No database, model, API endpoints, or third-party dependencies are involved.
"""

import argparse
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path


class PreviewServer(ThreadingHTTPServer):
    # Browser preload bursts and Docker's host bridge can exceed the stdlib's
    # default listen backlog. Avoid dropped connection attempts during navigation.
    request_queue_size = 128


class StaticHandler(SimpleHTTPRequestHandler):
    def end_headers(self):
        # A rebuilt preview must never retain an old HTML document or data index.
        self.send_header("Cache-Control", "no-store")
        self.send_header("X-Content-Type-Options", "nosniff")
        super().end_headers()


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--port", type=int, default=8765)
    parser.add_argument("--bind", default="127.0.0.1")
    args = parser.parse_args()
    directory = Path(__file__).resolve().parents[1] / "frontend/out"
    if not (directory / "index.html").is_file():
        parser.error("Build the static frontend before starting its preview")
    handler = partial(StaticHandler, directory=str(directory))
    with PreviewServer((args.bind, args.port), handler) as server:
        print(f"LedgerLens static preview: http://{args.bind}:{args.port}", flush=True)
        try:
            server.serve_forever()
        except KeyboardInterrupt:
            pass


if __name__ == "__main__":
    main()
