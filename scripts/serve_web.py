#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Serve the SomaFoodTracking web PWA build with SPA path fallback.

`npm run build` (soma-ts/) produces `soma-ts/apps/web/dist`. The router uses
path URLs (/scan, /journey/<lot>), so unknown paths must fall back to
index.html — plain http.server 404s them (mirrors deploy/nginx-web.conf).

Usage: python3 scripts/serve_web.py [port] [root]
"""
from __future__ import annotations

import sys
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path


class SpaHandler(SimpleHTTPRequestHandler):
    def do_GET(self):
        path = self.translate_path(self.path)
        if not Path(path).exists() and not self.path.startswith(("/assets/", "/icons/")):
            self.path = "/index.html"
        return super().do_GET()

    def log_message(self, format, *args):  # quieter logs
        sys.stderr.write("web-pwa: %s\n" % (format % args))


def main() -> None:
    port = int(sys.argv[1]) if len(sys.argv) > 1 else 8080
    root = (
        sys.argv[2]
        if len(sys.argv) > 2
        else str(Path(__file__).resolve().parent.parent / "soma-ts" / "apps" / "web" / "dist")
    )
    if not (Path(root) / "index.html").exists():
        sys.exit(f"No web build at {root} — run: cd soma-ts && npm run build")
    handler = partial(SpaHandler, directory=root)
    server = ThreadingHTTPServer(("0.0.0.0", port), handler)
    print(f"SomaFoodTracking web PWA: http://localhost:{port}  (serving {root})")
    server.serve_forever()


if __name__ == "__main__":
    main()
