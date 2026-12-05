#!/usr/bin/env python3
"""Local preview server that applies public/_headers, so CSP and friends are
tested the way Cloudflare Pages will serve them.

Usage: python3 scripts/serve.py [port]
"""
import http.server
import socketserver
import sys
from pathlib import Path

PUBLIC = Path(__file__).resolve().parent.parent / "public"
PORT = int(sys.argv[1]) if len(sys.argv) > 1 else 8098


def parse_headers() -> dict:
    """Return {pattern: {header: value}} from the _headers file."""
    rules: dict[str, dict[str, str]] = {}
    current = None
    for raw in (PUBLIC / "_headers").read_text().splitlines():
        line = raw.strip()
        if not line or line.startswith("#"):
            continue
        if not raw.startswith((" ", "\t")) and not line.endswith(":"):
            current = line.split("  ")[0].strip()
            rules.setdefault(current, {})
            continue
        if current and ":" in line:
            name, value = line.split(":", 1)
            rules[current][name.strip()] = value.strip()
    return rules


RULES = parse_headers()


def headers_for(path: str) -> dict:
    out: dict[str, str] = {}
    for pattern, values in RULES.items():
        if pattern == "/*" or path == pattern or path.startswith(pattern.rstrip("*")):
            out.update(values)
    return out


class Handler(http.server.SimpleHTTPRequestHandler):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, directory=str(PUBLIC), **kwargs)

    def guess_type(self, path):
        # Pages serves /health as JSON from the _headers rule; mirror that here
        # instead of sending a duplicate octet-stream Content-Type.
        if path == "/health":
            return "application/json"
        return super().guess_type(path)

    def send_head(self):
        if self.path == "/health":
            import io

            body = (PUBLIC / "health").read_bytes()
            self.send_response(200)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            return io.BytesIO(body)
        return super().send_head()

    def end_headers(self):
        for name, value in headers_for(self.path).items():
            self.send_header(name, value)
        super().end_headers()

    def log_message(self, *args):
        pass


socketserver.TCPServer.allow_reuse_address = True
with socketserver.TCPServer(("127.0.0.1", PORT), Handler) as httpd:
    print(f"serving {PUBLIC} on http://127.0.0.1:{PORT}")
    httpd.serve_forever()
