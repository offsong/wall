#!/usr/bin/env python3
"""Shuffle only "categories": "icon" entries in wallpapers.json files.

다른 항목의 위치와 파일 형식(한 줄에 한 항목)은 그대로 두고,
icon 항목들끼리만 자리를 섞는다.
"""

from __future__ import annotations

import argparse
import json
import random
import re
import subprocess
from pathlib import Path

ICON_LINE = re.compile(r'"categories"\s*:\s*"icon"')


def icon_urls(data) -> list:
    return sorted(x.get("url", "") for x in data
                  if isinstance(x, dict) and x.get("categories") == "icon")


def committed_text(path: Path) -> str | None:
    """git에 마지막으로 커밋된 버전. 새 파일이거나 git이 아니면 None."""
    try:
        r = subprocess.run(["git", "show", f"HEAD:./{path.name}"], cwd=path.parent,
                           capture_output=True, text=True, encoding="utf-8")
    except OSError:
        return None
    return r.stdout if r.returncode == 0 else None


def icons_changed(path: Path, current) -> bool:
    old = committed_text(path)
    if old is None:
        return True
    try:
        return icon_urls(json.loads(old)) != icon_urls(current)
    except ValueError:
        return True


def shuffle_file(path: Path, *, dry_run: bool) -> int:
    original = path.read_text(encoding="utf-8")
    current = json.loads(original)  # 원본이 정상 JSON인지 확인
    # 커밋된 버전과 icon 목록이 같으면 섞지 않는다 (불필요한 git 변경 방지).
    if not icons_changed(path, current):
        return 0

    lines = original.split("\n")
    idx = [i for i, line in enumerate(lines) if ICON_LINE.search(line)]
    if len(idx) < 2:
        return 0

    # 쉼표/들여쓰기는 자리에 남기고 본문만 섞는다.
    bodies = []
    for i in idx:
        s = lines[i].rstrip()
        bodies.append(s[:-1].rstrip() if s.endswith(",") else s)
    shuffled = bodies[:]
    random.shuffle(shuffled)
    for i, body in zip(idx, shuffled):
        s = lines[i].rstrip()
        lines[i] = body + ("," if s.endswith(",") else "")

    updated = "\n".join(lines)
    data = json.loads(updated)  # 결과도 정상 JSON인지 확인
    if sum(1 for x in data if isinstance(x, dict) and x.get("categories") == "icon") != len(idx):
        raise RuntimeError(f"{path}: icon 줄 수가 맞지 않음 (한 줄에 한 항목 형식이 아님?)")

    if not dry_run:
        path.write_text(updated, encoding="utf-8")
    return len(idx)


def main() -> int:
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("root", nargs="?", type=Path, default=Path(__file__).resolve().parent)
    p.add_argument("--dry-run", action="store_true")
    args = p.parse_args()

    files = total = 0
    for path in sorted(args.root.rglob("wallpapers.json")):
        try:
            n = shuffle_file(path, dry_run=args.dry_run)
        except Exception as e:  # 한 파일 문제로 전체가 멈추지 않게
            print(f"Skipped: {path} ({e})")
            continue
        if n:
            print(f"{'Would shuffle' if args.dry_run else 'Shuffled'}: {path} ({n} icon)")
            files += 1
            total += n
    print(f"{'Would shuffle' if args.dry_run else 'Shuffled'} {total} icon item(s) in {files} file(s).")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
