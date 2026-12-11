#!/usr/bin/env python3
"""Repo self-check for CI (standard library only).

Checks, on every push/PR:
  1. every *.svg is well-formed XML
  2. every *.json parses
  3. every local link / <img src> in markdown resolves to a file that exists

Exit 0 = clean. No third-party dependencies.
"""

from __future__ import annotations

import json
import os
import re
import sys

# NOTE: only files that live INSIDE this repository are parsed (never untrusted uploads),
# and the parser is used for well-formedness only -- XXE / billion-laughs are not part of
# this repo's threat model. Standard library only, by design (no CI dependencies).
import xml.etree.ElementTree as ET  # noqa: S405

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SKIP_DIRS = {".git"}

md_link_re = re.compile(r"\]\(([^)]+)\)")
img_src_re = re.compile(r'<img[^>]*?\bsrc="([^"]+)"')
errors: list[str] = []


def walk():
    for dp, dns, fns in os.walk(ROOT):
        dns[:] = [d for d in dns if d not in SKIP_DIRS]
        for fn in fns:
            yield os.path.join(dp, fn)


def rel(p: str) -> str:
    return os.path.relpath(p, ROOT).replace("\\", "/")


def is_external(target: str) -> bool:
    return target.startswith(("http://", "https://", "mailto:", "tel:", "#", "data:"))


for path in walk():
    if path.endswith(".svg"):
        try:
            ET.parse(path)
        except Exception as e:  # noqa: BLE001
            errors.append(f"SVG not well-formed: {rel(path)}: {e}")
    elif path.endswith(".json"):
        try:
            with open(path, encoding="utf-8") as fh:
                json.load(fh)
        except Exception as e:  # noqa: BLE001
            errors.append(f"JSON invalid: {rel(path)}: {e}")
    elif path.endswith(".md"):
        text = open(path, encoding="utf-8").read()
        targets = md_link_re.findall(text) + img_src_re.findall(text)
        for raw in targets:
            target = raw.split("#", 1)[0].strip().strip("<>").strip()
            if not target or is_external(target):
                continue
            resolved = os.path.normpath(os.path.join(os.path.dirname(path), target))
            if not os.path.exists(resolved):
                errors.append(f"broken local link in {rel(path)}: {raw}")

if errors:
    print("Repo self-check FAILED:")
    print("\n".join(f"  - {e}" for e in errors))
    sys.exit(1)

print("OK: all SVGs well-formed, all JSON valid, all local links resolve")
