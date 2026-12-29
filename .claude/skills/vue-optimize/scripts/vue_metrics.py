#!/usr/bin/env python3
"""Collect objective metrics for Vue SFCs so the analysis starts from facts.

Usage: python3 vue_metrics.py [path ...]   (default: client/src)

Prints one JSON document: per-file size split, mechanical red flags with line
numbers, and pairs of files whose templates overlap heavily (reuse candidates).
Judgment (is this really a problem? what to extract?) is left to the reader.
"""
import json
import re
import sys
from itertools import combinations
from pathlib import Path

EMOJI = re.compile("[\U0001F300-\U0001FAFF\u2600-\u27BF]")
BLOCK = re.compile(r"<(template|script|style)\b[^>]*>(.*?)</\1>", re.S)


def split_sfc(text):
    """Return {block: (start_line, body)} using the outermost blocks."""
    out = {}
    for m in BLOCK.finditer(text):
        name = m.group(1)
        if name in out:
            continue
        start = text.count("\n", 0, m.start(2)) + 1
        out[name] = (start, m.group(2))
    return out


def analyze(path):
    text = path.read_text(encoding="utf-8", errors="replace")
    blocks = split_sfc(text)
    size = {k: v[1].count("\n") for k, v in blocks.items()}
    flags = []

    def flag(kind, line, detail=""):
        flags.append({"kind": kind, "line": line, "detail": detail})

    tpl_start, tpl = blocks.get("template", (1, ""))
    for i, line in enumerate(tpl.split("\n")):
        n = tpl_start + i
        if "v-for" in line:
            key = re.search(r':key="([^"]+)"', line)
            idx = re.search(r"v-for=\"\(\s*\w+\s*,\s*(\w+)\s*\)", line)
            if key and idx and re.fullmatch(rf"\s*{idx.group(1)}\s*", key.group(1)):
                flag("v-for-index-key", n, line.strip()[:100])
            elif not key:
                # key may sit on a following line of the same tag; only flag if absent nearby
                nearby = "\n".join(tpl.split("\n")[i:i + 4])
                if ":key" not in nearby:
                    flag("v-for-no-key", n, line.strip()[:100])
        if re.search(r"\{\{[^}]*(\.filter\(|\.map\(|\.reduce\(|\.sort\()", line):
            flag("heavy-template-expression", n, line.strip()[:100])
        if EMOJI.search(line):
            flag("emoji-in-ui", n, line.strip()[:100])
        if re.search(r'@click="[^"]*;[^"]*;', line):
            flag("long-inline-handler", n, line.strip()[:100])

    scr_start, scr = blocks.get("script", (1, ""))
    for i, line in enumerate(scr.split("\n")):
        n = scr_start + i
        if "new Date(" in line and "isNaN" not in scr[max(0, 0):]:
            flag("unvalidated-date", n, line.strip()[:100])
        if re.search(r"watch\(\s*\[?[^)]*deep\s*:\s*true", line):
            flag("deep-watcher", n, line.strip()[:100])

    counts = {
        "v-if": len(re.findall(r"\bv-if\b", tpl)),
        "v-show": len(re.findall(r"\bv-show\b", tpl)),
        "v-for": len(re.findall(r"\bv-for\b", tpl)),
        "computed": len(re.findall(r"\bcomputed\(", scr)),
        "watch": len(re.findall(r"\bwatch(Effect)?\(", scr)),
        "ref": len(re.findall(r"\bref\(", scr)),
        "methods_block": bool(re.search(r"\bmethods\s*:", scr)),
        "options_and_composition": bool(re.search(r"\bdata\s*\(\s*\)", scr)) and "setup(" in scr,
    }
    # Normalised template lines, used for cross-file duplication.
    shingles = {
        re.sub(r"\s+", " ", ln.strip())
        for ln in tpl.split("\n")
        if len(ln.strip()) > 25
    }
    return {
        "file": str(path),
        "lines": {"total": text.count("\n") + 1, **size},
        "oversized": size.get("template", 0) > 100 or size.get("script", 0) > 150,
        "counts": counts,
        "flags": flags,
    }, shingles


def main():
    roots = [Path(p) for p in (sys.argv[1:] or ["client/src"])]
    files = []
    for r in roots:
        files += [r] if r.is_file() else sorted(r.rglob("*.vue"))
    results, shingle_map = [], {}
    for f in files:
        res, sh = analyze(f)
        results.append(res)
        shingle_map[res["file"]] = sh

    dupes = []
    for a, b in combinations(shingle_map, 2):
        sa, sb = shingle_map[a], shingle_map[b]
        if not sa or not sb:
            continue
        shared = len(sa & sb)
        score = shared / min(len(sa), len(sb))
        if shared >= 8 and score >= 0.25:
            dupes.append({"a": a, "b": b, "shared_lines": shared, "overlap": round(score, 2)})
    dupes.sort(key=lambda d: -d["overlap"])

    json.dump({"files": results, "template_overlap": dupes[:25]}, sys.stdout, indent=1)
    print()


if __name__ == "__main__":
    main()
