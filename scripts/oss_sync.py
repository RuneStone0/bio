#!/usr/bin/env python3
"""Refresh the Open source section from GitHub.

Counts merged and open pull requests authored by RuneStone0 on projects he does
not own, and rewrites the generated block in public/index.html and
public/llms-full.txt between the oss:auto markers. Copy (descriptions, order,
logos) lives in ROWS below; only the counts, links and the totals line are
generated.

Usage:
  python3 scripts/oss_sync.py            # fetch, rewrite, report
  python3 scripts/oss_sync.py --check    # exit 3 if the committed block is stale

Needs gh on PATH and GH_TOKEN in the environment.
"""
from __future__ import annotations

import json
import os
import re
import subprocess
import sys
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
OWNER = "RuneStone0"
QUERY = "is%3Apr+author%3ARuneStone0"

ARROW = (
    '<svg class="go" width="11" height="11" viewBox="0 0 12 12" aria-hidden="true" '
    'focusable="false"><path d="M2.5 9.5 9.5 2.5M4 2.5h5.5V8" fill="none" '
    'stroke="currentColor" stroke-width="1.4" stroke-linecap="square"/></svg>'
)

# Page order is deliberate: biggest contribution first, then the project whose
# pull requests are still open, then the older fixes.
ROWS = [
    {
        "repo": "openooxml/betteroffice",
        "name": "betteroffice",
        "desc": "Native OOXML engines in Rust for DOCX, XLSX and PPTX, compiled to WASM. "
                "Merged fixes across the layout engine, XLSX calculation and PPTX renderer, "
                "a Danish locale, and opt-in autosave in the editors.",
        "logos": [("betteroffice-dark.svg", "only-dark"), ("betteroffice-light.svg", "only-light")],
    },
    {
        "repo": "omacom/omarchy",
        "name": "omarchy",
        "desc": "The Arch-based desktop setup my own machine runs. Pull requests open for a "
                "face-authentication path on the lock screen, checking the password when typing "
                "pauses, and a Setup entry for sleep and lock.",
        "logos": [("omarchy.png", "")],
    },
    {
        "repo": "bitshares/python-bitshares",
        "name": "python-bitshares",
        "desc": "Contributor to the Python library for the BitShares decentralized exchange, "
                "including a fix for an endless loop when casting amounts.",
        "logos": [("python-bitshares.svg", "")],
    },
    {
        "repo": "verdaccio/verdaccio",
        "name": "verdaccio",
        "desc": "The lightweight private npm registry. A merged fix that returned 401 instead of "
                "200 for invalid credentials on the user endpoint, with integration tests.",
        "logos": [("verdaccio.svg", "")],
    },
]

LLMS_STATIC_TAIL = (
    "- 21 Lessons (21 Lektioner): Gigi's bitcoin book, translated into Danish. The book is open "
    "source and the translation is public: https://github.com/Shop21DK/21-Lektioner . "
    "Printed edition: https://shop21.dk/21-lektioner/"
)

START = "<!-- oss:auto:start -->"
END = "<!-- oss:auto:end -->"


def gh_search(extra: list[str]) -> list[dict]:
    cmd = ["gh", "search", "prs", "--author", OWNER, *extra, "--limit", "400",
           "--json", "repository,state,closedAt,url,title"]
    out = subprocess.run(cmd, capture_output=True, text=True, timeout=180)
    if out.returncode != 0:
        raise SystemExit(f"gh search failed: {out.stderr.strip()[:400]}")
    return json.loads(out.stdout or "[]")


def fetch() -> tuple[Counter, Counter]:
    merged = gh_search(["--merged"])
    opened = gh_search(["--state", "open"])
    m = Counter(d["repository"]["nameWithOwner"] for d in merged
                if not d["repository"]["nameWithOwner"].startswith(OWNER + "/"))
    o = Counter(d["repository"]["nameWithOwner"] for d in opened
                if not d["repository"]["nameWithOwner"].startswith(OWNER + "/"))
    return m, o


def plural(n: int, word: str = "pull request") -> str:
    return f"{n} {word}" + ("" if n == 1 else "s")


def counts(merged: int, opened: int) -> str:
    parts = []
    if merged:
        parts.append(f"{merged} merged")
    if opened:
        parts.append(f"{opened} open")
    return " · ".join(parts) or "no pull requests yet"


def render_html(m: Counter, o: Counter) -> str:
    rows = []
    for r in ROWS:
        repo = r["repo"]
        logos = "".join(
            f'<img{(" class=" + chr(34) + cls + chr(34)) if cls else ""} '
            f'src="/img/oss/{f}" alt="" width="44" height="44" loading="lazy" decoding="async">'
            for f, cls in r["logos"]
        )
        link = f"https://github.com/{repo}/pulls?q={QUERY}"
        rows.append(
            '      <article class="oss-row">\n'
            f'        <span class="oss-logo">{logos}</span>\n'
            f'        <h3 class="oss-name">{r["name"]}</h3>\n'
            f'        <p class="oss-desc">{r["desc"]}</p>\n'
            f'        <a class="oss-link" href="{link}">{counts(m[repo], o[repo])}{ARROW}</a>\n'
            "      </article>"
        )
    total_m, total_o = sum(m.values()), sum(o.values())
    total = (
        f"{total_m} merged pull requests across {len(m)} other projects, plus {total_o} open. "
        "Counts read from GitHub every week."
    )
    body = '<div class="oss">\n' + "\n".join(rows) + "\n    </div>\n" \
           f'    <p class="oss-total">{total}</p>'
    # No leading indent on the markers: the indentation already in the file
    # before the start marker survives the splice, so re-running is a no-op.
    return f"{START}\n    {body}\n    {END}"


def render_llms(m: Counter, o: Counter) -> str:
    lines = []
    for r in ROWS:
        repo = r["repo"]
        link = f"https://github.com/{repo}/pulls?q={QUERY}"
        lines.append(f"- {r['name']}: {r['desc']} {counts(m[repo], o[repo])}. {link}")
    total_m, total_o = sum(m.values()), sum(o.values())
    lines.append(
        f"- Totals: {total_m} merged pull requests across {len(m)} projects other than his own, "
        f"{total_o} open. Counts refreshed weekly from GitHub."
    )
    lines.append(LLMS_STATIC_TAIL)
    return START + "\n" + "\n".join(lines) + "\n" + END


def splice(path: Path, block: str) -> bool:
    text = path.read_text()
    if START not in text or END not in text:
        raise SystemExit(f"{path.name}: oss:auto markers missing")
    new = re.sub(re.escape(START) + r".*?" + re.escape(END), lambda _: block, text, flags=re.S)
    if new == text:
        return False
    path.write_text(new)
    return True


def main() -> int:
    check = "--check" in sys.argv
    m, o = fetch()
    html_path = ROOT / "public/index.html"
    llms_path = ROOT / "public/llms-full.txt"
    before_html = html_path.read_text()
    changed = splice(html_path, render_html(m, o))
    changed = splice(llms_path, render_llms(m, o)) or changed
    if check:
        if changed:
            html_path.write_text(before_html)
            print("oss block is stale", file=sys.stderr)
            return 3
        print("oss block is current")
        return 0
    print(
        f"merged={sum(m.values())} across {len(m)} repos, open={sum(o.values())} "
        f"across {len(o)} repos, changed={changed}"
    )
    for r in ROWS:
        print(f"  {r['repo']}: {counts(m[r['repo']], o[r['repo']])}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
