#!/usr/bin/env python3
"""Extract the enabled Morphe patch keys from a decoded youtube_prefs.xml.

The v1.0.1 base was built by YT Pro with a Morphe patch set. Every enabled
patch leaves one or more preferences in res/xml/youtube_prefs.xml, so the
preference keys are a reliable inventory of what the base already contains.

Usage:
    python ci/extract-patch-list.py work/res/xml/youtube_prefs.xml
    python ci/extract-patch-list.py prefs.xml -o ci/base-patches.txt

Output: a sorted list of `morphe_*` keys, plus a count. Our own keys
(`tyt_*`) are listed separately so they are not mistaken for base patches.
"""
from __future__ import annotations

import argparse
import re
import sys
from pathlib import Path

MORPHE_KEY = re.compile(r'android:key="(morphe_[^"]+)"')
# The v1.0.1 base is a Morphe fork whose extension was renamed to
# com.gold.extension, so its patch preferences use youtube_* keys.
YOUTUBE_KEY = re.compile(r'android:key="(youtube_[^"]+)"')
TYT_KEY = re.compile(r'android:key="(tyt_[^"]+)"')


def extract(path: Path) -> tuple[list[str], list[str], list[str]]:
    text = path.read_text(encoding="utf-8")
    morphe = sorted(set(MORPHE_KEY.findall(text)))
    youtube = sorted(set(YOUTUBE_KEY.findall(text)))
    tyt = sorted(set(TYT_KEY.findall(text)))
    return morphe, youtube, tyt


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("prefs", type=Path, help="decoded res/xml/youtube_prefs.xml")
    parser.add_argument("-o", "--output", type=Path, help="write the list to a file")
    args = parser.parse_args()

    if not args.prefs.is_file():
        print(f"FAIL: {args.prefs} not found", file=sys.stderr)
        return 2

    morphe, youtube, tyt = extract(args.prefs)
    lines = [
        f"# source: {args.prefs}",
        f"# morphe preference keys: {len(morphe)}",
        *morphe,
        f"# youtube preference keys: {len(youtube)}",
        *youtube,
        f"# tyt preference keys: {len(tyt)}",
        *tyt,
        "",
    ]
    text = "\n".join(lines)
    if args.output:
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_text(text, encoding="utf-8")
        print(f"wrote {args.output} ({len(morphe)} morphe, "
              f"{len(youtube)} youtube, {len(tyt)} tyt keys)")
    else:
        print(text)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
