#!/usr/bin/env python3
"""Status line: model · repo@branch · active task (or setup hint)."""
import json
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.realpath(__file__)), "..", "lib"))
import board  # noqa: E402


def main():
    try:
        data = json.load(sys.stdin)
    except ValueError:
        data = {}
    cwd = (data.get("workspace") or {}).get("current_dir") or data.get("cwd") or os.getcwd()
    model = (data.get("model") or {}).get("display_name") or ""
    parts = [model] if model else []

    root = board.repo_root(cwd)
    if root:
        branch = (board.git(["rev-parse", "--abbrev-ref", "HEAD"], root) or "").strip()
        parts.append(f"{os.path.basename(root)}@{branch}" if branch else os.path.basename(root))
        bl = board.find_backlog(root)
        if bl:
            b = board.board(bl)
            if b["active"]:
                first = b["active"][0]
                more = f" +{len(b['active']) - 1}" if len(b["active"]) > 1 else ""
                parts.append(f"▶ {first['id']} {first.get('title', '')[:40]}{more}")
            else:
                parts.append(f"no active task · {len(b['todo'])} to do")
        elif not board.is_ignored(root):
            parts.append("not set up: /bootstrap-project")
    print(" · ".join(parts))


if __name__ == "__main__":
    try:
        main()
    except Exception:
        print("")
