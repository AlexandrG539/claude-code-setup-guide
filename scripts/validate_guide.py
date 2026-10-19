#!/usr/bin/env python3
"""Validate guide invariants: chapter frontmatter, line limits, links, stamps, samples.

Run from the repo root: python3 scripts/validate_guide.py [--links]
Exit 0 = all checks pass; exit 1 = violations printed to stdout.
--links additionally checks that every external URL answers (slow; not for the hook).
"""
import glob
import json
import os
import re
import sys

REQUIRED_FIELDS = ("description", "read_when", "topics", "verified", "claude_code_version")
MAX_LINES = 500          # official SKILL.md guidance, applied to chapters
MAX_DESCRIPTION = 1024   # official frontmatter description cap

errors = []
chapters = sorted(glob.glob("chapters/*.md"))
if not chapters:
    print("ERROR: no chapters/*.md found — run from the repo root")
    sys.exit(1)

try:
    import yaml  # type: ignore
except ImportError:  # pragma: no cover
    yaml = None

FENCE_RE = re.compile(r"^```([\w+-]*)[^\n]*\n(.*?)^```", re.M | re.S)


def check_fences(path, text):
    """Every ```json fence must parse; every YAML frontmatter block inside a
    yaml/markdown fence must parse as a mapping (catches broken samples)."""
    for lang, body in FENCE_RE.findall(text):
        lang = lang.lower()
        if lang == "json":
            try:
                json.loads(body)
            except ValueError as e:
                errors.append(f"{path}: invalid JSON sample ({e}): {body.strip().splitlines()[0][:60]}")
        elif lang in ("yaml", "yml", "markdown", "md") and yaml is not None:
            m = re.match(r"\s*---\n(.*?)\n---(?:\n|$)", body, re.S)
            if not m:
                continue
            fm = m.group(1)
            # Strip trailing "# comment" annotations the guide uses in samples.
            try:
                data = yaml.safe_load(fm)
            except yaml.YAMLError as e:
                errors.append(f"{path}: invalid YAML frontmatter sample ({str(e).splitlines()[0]})")
                continue
            if not isinstance(data, dict):
                errors.append(f"{path}: YAML frontmatter sample is not a mapping")


versions = set()
verified_dates = set()
for path in chapters:
    text = open(path, encoding="utf-8").read()
    lines = text.count("\n") + 1
    if lines > MAX_LINES:
        errors.append(f"{path}: {lines} lines exceeds the {MAX_LINES}-line target")
    m = re.match(r"^---\n(.*?)\n---\n", text, re.S)
    if not m:
        errors.append(f"{path}: missing YAML frontmatter")
        continue
    fm = m.group(1)
    for field in REQUIRED_FIELDS:
        if not re.search(rf"^{field}:", fm, re.M):
            errors.append(f"{path}: frontmatter missing `{field}`")
    desc = re.search(r'^description:\s*"(.*?)"\s*$', fm, re.M)
    if desc and len(desc.group(1)) > MAX_DESCRIPTION:
        errors.append(f"{path}: description exceeds {MAX_DESCRIPTION} chars")
    ver = re.search(r'^claude_code_version:\s*"?([\d.]+)"?', fm, re.M)
    if ver:
        versions.add(ver.group(1))
    vd = re.search(r"^verified:\s*(\d{4}-\d{2}-\d{2})", fm, re.M)
    if vd:
        verified_dates.add(vd.group(1))
    else:
        errors.append(f"{path}: `verified` is not an ISO date")
    check_fences(path, text)

if len(versions) > 1:
    errors.append(f"chapters disagree on claude_code_version: {sorted(versions)}")
if len(verified_dates) > 1:
    errors.append(f"chapters disagree on verified date: {sorted(verified_dates)}")

readme = open("README.md", encoding="utf-8").read()
check_fences("README.md", readme)

# All relative markdown links must resolve.
for path in ["README.md"] + chapters:
    text = open(path, encoding="utf-8").read()
    base = os.path.dirname(path)
    for link in re.findall(r"\]\((?!https?://|#|mailto:)([^)#]+)(?:#[^)]*)?\)", text):
        target = os.path.normpath(os.path.join(base, link))
        if not os.path.exists(target):
            errors.append(f"{path}: broken relative link -> {link}")

# Every chapter must be linked from README (routing table) and from llms.txt.
for path in chapters:
    name = os.path.basename(path)
    if f"chapters/{name}" not in readme:
        errors.append(f"README.md: chapter not linked -> {name}")

# Every raw URL in llms.txt must map to a file in the repo; every chapter must appear;
# the llms.txt stamp must match the chapter stamps.
if os.path.exists("llms.txt"):
    llms = open("llms.txt", encoding="utf-8").read()
    for url_path in re.findall(r"raw\.githubusercontent\.com/[^/]+/[^/]+/main/([^)\s]+)", llms):
        if not os.path.exists(url_path):
            errors.append(f"llms.txt: URL points to missing file -> {url_path}")
    for path in chapters:
        if path not in llms:
            errors.append(f"llms.txt: chapter not listed -> {path}")
    if versions and len(versions) == 1:
        (only_version,) = versions
        if f"Claude Code {only_version}" not in llms:
            errors.append(f"llms.txt: stamp does not mention Claude Code {only_version}")
    if verified_dates and len(verified_dates) == 1:
        (only_date,) = verified_dates
        if only_date not in llms:
            errors.append(f"llms.txt: stamp does not mention verified date {only_date}")
else:
    errors.append("llms.txt missing from repo root")

# README header stamp must match chapter frontmatter version and date.
if versions and len(versions) == 1:
    (only_version,) = versions
    if f"**{only_version}**" not in readme:
        errors.append(f"README.md: header does not mention Claude Code **{only_version}**")
if verified_dates and len(verified_dates) == 1:
    (only_date,) = verified_dates
    if f"**{only_date}**" not in readme:
        errors.append(f"README.md: header does not mention verified date **{only_date}**")

# Optional: external links must answer (HEAD, falling back to GET).
if "--links" in sys.argv:
    import urllib.request
    import urllib.error
    seen = set()
    for path in ["README.md", "llms.txt"] + chapters:
        text = open(path, encoding="utf-8").read()
        for url in re.findall(r"https?://[^\s)>\]\"']+", text):
            url = url.rstrip(".,;:`")
            # Placeholders and example hosts are not real links.
            if "<" in url or "example." in url or ".internal/" in url:
                continue
            if url in seen:
                continue
            seen.add(url)
            ok = False
            for method in ("HEAD", "GET"):
                try:
                    req = urllib.request.Request(url, method=method, headers={"User-Agent": "Mozilla/5.0 (guide-validator)"})
                    with urllib.request.urlopen(req, timeout=20) as resp:
                        ok = resp.status < 400
                except urllib.error.HTTPError as e:
                    # 401/403/405: the host answered (auth-gated endpoint, bot protection,
                    # or HEAD not allowed) — the link is not dead.
                    ok = e.code < 400 or e.code in (401, 403, 405)
                except Exception:
                    ok = False
                if ok:
                    break
            if not ok:
                errors.append(f"{path}: external link failed -> {url}")

if errors:
    print(f"GUIDE VALIDATION FAILED ({len(errors)} issue(s)):")
    for e in errors:
        print(f" - {e}")
    sys.exit(1)
print(f"guide validation passed: {len(chapters)} chapters, llms.txt, README consistent")
