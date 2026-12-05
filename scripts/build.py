#!/usr/bin/env python3
"""Post-edit build step: stamp the CSP hash for the inline JSON-LD and the health file.

Run after any change to index.html:  python3 scripts/build.py
"""
import base64
import datetime as dt
import hashlib
import json
import re
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
PUBLIC = ROOT / "public"
HTML = (PUBLIC / "index.html").read_text()
HEADERS = PUBLIC / "_headers"
HEALTH = PUBLIC / "health"


def jsonld_hash(html: str) -> str:
    match = re.search(
        r'<script type="application/ld\+json">(.*?)</script>', html, re.S
    )
    if not match:
        raise SystemExit("no JSON-LD block found in index.html")
    payload = match.group(1)
    # Browsers hash the exact element text, without HTML entity decoding beyond
    # what the parser does; this block has no entities.
    digest = hashlib.sha256(payload.encode("utf-8")).digest()
    return "sha256-" + base64.b64encode(digest).decode("ascii")


def commit() -> str:
    try:
        return subprocess.check_output(
            ["git", "-C", str(ROOT), "rev-parse", "--short", "HEAD"],
            text=True,
            stderr=subprocess.DEVNULL,
        ).strip()
    except Exception:
        return "dev"


hash_value = jsonld_hash(HTML)
headers = HEADERS.read_text()
headers = re.sub(
    r"script-src 'self' 'sha256-[^']*'",
    f"script-src 'self' '{hash_value}'",
    headers,
)
HEADERS.write_text(headers)

HEALTH.write_text(
    json.dumps(
        {
            "status": "ok",
            "site": "me.rtk-cv.dk",
            "built_at": dt.datetime.now(dt.timezone.utc)
            .replace(microsecond=0)
            .isoformat()
            .replace("+00:00", "Z"),
            "commit": commit(),
        },
        indent=2,
    )
    + "\n"
)

print("jsonld", hash_value)
print("health", HEALTH.read_text().strip())
