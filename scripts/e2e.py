#!/usr/bin/env python3
"""Data-driven smoke test for the public surface, from tests/e2e/baseline.json.

Every route, artefact and header the site promises is listed in the manifest;
this script serves public/ through scripts/serve.py (so _headers applies) and
fails if any entry drifts. Add an entry for every fixed bug, as the standard
requires.

Usage: python3 scripts/e2e.py [base_url]
"""
import json
import socket
import subprocess
import sys
import time
import urllib.error
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
MANIFEST = json.loads((ROOT / "tests/e2e/baseline.json").read_text())
PORT = 8097


def free(port: int) -> bool:
    with socket.socket() as s:
        return s.connect_ex(("127.0.0.1", port)) != 0


def start_server() -> subprocess.Popen | None:
    if not free(PORT):
        return None
    proc = subprocess.Popen(
        [sys.executable, str(ROOT / "scripts/serve.py"), str(PORT)],
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
    )
    for _ in range(50):
        if not free(PORT):
            return proc
        time.sleep(0.1)
    proc.kill()
    raise SystemExit("server did not start")


def check(base: str, entry: dict) -> list[str]:
    url = base + entry["path"]
    problems: list[str] = []
    try:
        with urllib.request.urlopen(url, timeout=10) as r:
            body = r.read()
            status, ctype, headers = r.status, r.headers.get("content-type", ""), r.headers
    except urllib.error.HTTPError as e:
        return [f"{entry['id']} {entry['path']}: HTTP {e.code}"]
    except Exception as e:  # noqa: BLE001
        return [f"{entry['id']} {entry['path']}: {e}"]

    if status != entry.get("status", 200):
        problems.append(f"{entry['id']}: status {status}, want {entry.get('status', 200)}")
    if entry.get("type") and not ctype.startswith(entry["type"]):
        problems.append(f"{entry['id']}: content-type {ctype!r}, want {entry['type']}")
    text = body.decode("utf-8", "replace")
    for needle in entry.get("must_contain", []):
        if needle not in text:
            problems.append(f"{entry['id']}: missing {needle!r}")
    for key in entry.get("json_keys", []):
        try:
            if key not in json.loads(text):
                problems.append(f"{entry['id']}: json missing {key!r}")
        except json.JSONDecodeError:
            problems.append(f"{entry['id']}: not valid JSON")
    return problems


def check_header(base: str, spec: dict) -> list[str]:
    try:
        with urllib.request.urlopen(base + spec["path"], timeout=10) as r:
            value = r.headers.get(spec["header"], "")
    except Exception as e:  # noqa: BLE001
        return [f"header {spec['header']} on {spec['path']}: {e}"]
    if spec["contains"] not in value:
        return [f"header {spec['header']} on {spec['path']}: {value!r} lacks {spec['contains']!r}"]
    return []


def main() -> int:
    base = sys.argv[1].rstrip("/") if len(sys.argv) > 1 else f"http://127.0.0.1:{PORT}"
    proc = start_server()
    problems: list[str] = []
    try:
        for entry in MANIFEST["pages"]:
            result = check(base, entry)
            print(("FAIL " if result else "ok   ") + entry["id"])
            problems += result
        for spec in MANIFEST["headers"]:
            result = check_header(base, spec)
            print(("FAIL " if result else "ok   ") + f"header {spec['header']} {spec['path']}")
            problems += result
    finally:
        if proc:
            proc.terminate()
            proc.wait(timeout=5)

    if problems:
        print("\n".join(["", *problems]), file=sys.stderr)
        print(f"{len(problems)} problem(s)", file=sys.stderr)
        return 1
    print(f"{len(MANIFEST['pages'])} pages + {len(MANIFEST['headers'])} headers: all pass")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
