#!/usr/bin/env python3
"""Serve the pinned Research Studio reader from a selected local research store.

The browser remains read-only. This adapter performs a fresh database read and
catalogue validation on every catalogue request. It exposes no SQL endpoint.
"""
from __future__ import annotations
import argparse
import importlib.util
import json
import mimetypes
import os
from pathlib import Path
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import unquote, urlsplit
import transfer

ROOT = Path(__file__).resolve().parent
spec = importlib.util.spec_from_file_location("retained_studio", ROOT / "reader" / "studio.py")
studio = importlib.util.module_from_spec(spec)
spec.loader.exec_module(studio)

def make_server(*, backend, sqlite_path=None, pg=None, port=0):
    if backend not in {"sqlite", "postgres"}:
        raise ValueError("Choose sqlite or postgres")
    if backend == "sqlite" and not Path(sqlite_path).is_file():
        raise ValueError("Source SQLite database is missing")
    web = ROOT / "reader" / "web"

    def catalogue():
        value = (transfer.catalog_sqlite(sqlite_path) if backend == "sqlite"
                 else transfer.catalog_postgres(pg))
        studio.validate_catalog(value)
        return value

    class Handler(BaseHTTPRequestHandler):
        def do_GET(self):
            self.respond(True)
        def do_HEAD(self):
            self.respond(False)
        def reject_method(self):
            self.send_response(405)
            self.send_header("Allow", "GET, HEAD")
            self.send_header("Content-Length", "0")
            self.end_headers()
        do_POST = do_PUT = do_PATCH = do_DELETE = reject_method

        def respond(self, body):
            host = self.headers.get("Host", "").split(":")[0].lower()
            if host not in {"127.0.0.1", "localhost"}:
                self.send_error(403)
                return
            route = unquote(urlsplit(self.path).path)
            try:
                if route == "/health":
                    value = {"ok": True, "backend": backend,
                             "scope": "Reader process readiness; source integrity checked on catalogue reads."}
                    payload, mime = json.dumps(value).encode(), "application/json"
                elif route == "/api/catalog":
                    payload = json.dumps(catalogue(), ensure_ascii=False, allow_nan=False).encode()
                    mime = "application/json"
                elif route == "/api/queries":
                    catalogue()
                    value = (transfer.query_sqlite(sqlite_path) if backend == "sqlite"
                             else transfer.query_postgres(pg))
                    payload, mime = json.dumps(value, ensure_ascii=False, allow_nan=False).encode(), "application/json"
                elif route == "/favicon.ico":
                    self.send_response(204)
                    self.send_header("Content-Length", "0")
                    self.end_headers()
                    return
                elif route in {"/", "/index.html", "/app.js", "/style.css"}:
                    filename = "index.html" if route == "/" else route[1:]
                    payload = (web / filename).read_bytes()
                    mime = mimetypes.guess_type(filename)[0] or "application/octet-stream"
                else:
                    self.send_error(404)
                    return
            except Exception:
                # SQL errors and private connection settings belong to the
                # operator's local diagnostics, never an HTTP error body.
                self.send_error(503, "Current research store failed validation")
                return
            self.send_response(200)
            self.send_header("Content-Type", mime + "; charset=utf-8")
            self.send_header("Content-Length", str(len(payload)))
            self.send_header("Cache-Control", "no-store")
            self.send_header("X-Research-Store", backend)
            self.send_header("X-Content-Type-Options", "nosniff")
            self.send_header("Referrer-Policy", "no-referrer")
            self.send_header("Content-Security-Policy", "default-src 'self'; script-src 'self'; style-src 'self'; img-src 'self' data:; connect-src 'self'; object-src 'none'; base-uri 'none'; frame-ancestors 'none'")
            self.end_headers()
            if body:
                self.wfile.write(payload)

        def log_message(self, fmt, *args):
            print(fmt % args, flush=True)
    return ThreadingHTTPServer(("127.0.0.1", port), Handler)

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--backend", choices=["sqlite", "postgres"], required=True)
    parser.add_argument("--sqlite")
    parser.add_argument("--pg-config", type=Path)
    parser.add_argument("--port", type=int, default=0)
    parser.add_argument("--ready", type=Path)
    args = parser.parse_args()
    pg = json.loads(args.pg_config.read_text()) if args.pg_config else None
    with make_server(backend=args.backend, sqlite_path=args.sqlite, pg=pg, port=args.port) as server:
        ready = {"url": f"http://127.0.0.1:{server.server_port}/", "backend": args.backend, "pid": os.getpid()}
        if args.ready:
            args.ready.write_text(json.dumps(ready) + "\n", encoding="utf-8")
        print(json.dumps(ready), flush=True)
        server.serve_forever()

if __name__ == "__main__":
    main()
