#!/usr/bin/env python3
"""Drift check for the machine-readable mirror.

llms-full.txt is curated prose, not generated, so it can silently fall behind
the page when a project is added or renamed. This gate fails when a section
title or outbound project link on the page is missing from llms-full.txt.

Usage: python3 scripts/check_llms.py
"""
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
html = (ROOT / "public/index.html").read_text()
full = (ROOT / "public/llms-full.txt").read_text().lower()

titles = [re.sub(r"<[^>]+>", "", t).strip() for t in re.findall(r"<h3[^>]*>(.*?)</h3>", html, re.S)]
titles = [t for t in titles if t]

STOP = {"then", "and", "the", "with", "from", "into", "also", "work"}


def tokens(title: str) -> set[str]:
    words = re.findall(r"[A-Za-z0-9][A-Za-z0-9.+-]{3,}", title)
    return {w.lower() for w in words if w.lower() not in STOP}

hrefs = re.findall(r'href="(https?://[^"]+)"', html)
hrefs = sorted({h.rstrip("/") for h in hrefs if "me.rtk-cv.dk" not in h})

problems = []
for title in titles:
    missing = [t for t in tokens(title) if t not in full]
    if missing:
        problems.append(f"section {title!r} is on the page but not in llms-full.txt (missing {missing})")
for href in hrefs:
    if href.lower() not in full:
        problems.append(f"link {href} is on the page but not in llms-full.txt")

if problems:
    print("\n".join(problems), file=sys.stderr)
    raise SystemExit(f"{len(problems)} drift problem(s)")

print(f"{len(titles)} section titles and {len(hrefs)} outbound links match llms-full.txt")
