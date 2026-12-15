#!/usr/bin/env python3
"""Post-edit build step: stamp the CSP hash for the inline JSON-LD and the health file.

Run after any change to index.html:  python3 scripts/build.py
"""
import base64
import datetime as dt
import hashlib
import json
import os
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
    # Cloudflare Pages and GitHub Actions both export the exact commit being
    # built. Prefer that: git rev-parse in a fresh checkout can lag the push.
    for key in ("CF_PAGES_COMMIT_SHA", "GITHUB_SHA"):
        sha = os.environ.get(key, "").strip()
        if sha:
            return sha[:7]
    try:
        return subprocess.check_output(
            ["git", "-C", str(ROOT), "rev-parse", "--short", "HEAD"],
            text=True,
            stderr=subprocess.DEVNULL,
        ).strip()
    except Exception:
        return "dev"


def commit_date() -> str:
    """Date of the last commit, in UTC.

    Reading the epoch timestamp and converting it here keeps the stamped
    sitemap identical on a machine in Mountain time and on a CI runner in UTC.
    """
    # The date the page itself last changed, not the date of the newest commit:
    # otherwise every push on a new day restamps the sitemap and CI fails.
    try:
        out = subprocess.check_output(
            ["git", "-C", str(ROOT), "log", "-1", "--format=%cs", "--", "public/index.html"],
            text=True,
            stderr=subprocess.DEVNULL,
        ).strip()
        if out:
            return out
        raise ValueError("no commit date for public/index.html")
    except Exception:
        return dt.datetime.now(dt.timezone.utc).date().isoformat()


hash_value = jsonld_hash(HTML)

# Cache-bust the stylesheets. Cloudflare serves them with max-age=14400, so a
# browser that has the old file keeps the old layout for four hours while it
# picks up the new HTML. A content hash in the query string makes the pair
# move together.
CSS_FILES = {
    "styles.css": PUBLIC / "styles.css",
    "case.css": PUBLIC / "politiupdate" / "case.css",
}
versions = {
    name: hashlib.sha256(path.read_bytes()).hexdigest()[:8]
    for name, path in CSS_FILES.items()
    if path.exists()
}
JS_FILES = {
    "contrib.js": PUBLIC / "js" / "contrib.js",
}
js_versions = {
    name: hashlib.sha256(path.read_bytes()).hexdigest()[:8]
    for name, path in JS_FILES.items()
    if path.exists()
}
for page in (PUBLIC / "index.html", PUBLIC / "politiupdate" / "index.html"):
    if not page.exists():
        continue
    source = page.read_text()
    for name, v in versions.items():
        source = re.sub(
            rf'(href="[^"]*{re.escape(name)})(\?v=[0-9a-f]+)?"',
            rf'\1?v={v}"',
            source,
        )
    for name, v in js_versions.items():
        source = re.sub(
            rf'(src="[^"]*{re.escape(name)})(\?v=[0-9a-f]+)?"',
            rf'\1?v={v}"',
            source,
        )
    if source != page.read_text():
        page.write_text(source)

# Extra script hosts allowed in the CSP, while Cloudflare Web Analytics
# injects its beacon into HTML at the edge (automatic setup on rtk-cv.dk).
SCRIPT_SRC_HOSTS = " https://static.cloudflareinsights.com"

headers = HEADERS.read_text()
headers = re.sub(
    r"script-src [^;]*'sha256-[^']*'",
    f"script-src 'self'{SCRIPT_SRC_HOSTS} '{hash_value}'",
    headers,
)
HEADERS.write_text(headers)

SITEMAP = PUBLIC / "sitemap.xml"
sitemap = SITEMAP.read_text()
SITEMAP.write_text(
    re.sub(r"<lastmod>[^<]*</lastmod>", f"<lastmod>{commit_date()}</lastmod>", sitemap)
)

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
