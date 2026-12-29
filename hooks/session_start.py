#!/usr/bin/env python3
"""SessionStart hook: show the Backlog.md board, or point to /bootstrap-project.

Reads the hook JSON on stdin. Prints hook JSON on stdout. Never fails the session:
any error ends silently.
"""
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
    cwd = data.get("cwd") or os.getcwd()
    session_id = data.get("session_id") or ""

    root = board.repo_root(cwd)
    if not root or board.is_ignored(root):
        return
    board.cleanup_state()
    name = os.path.basename(root)
    bl = board.find_backlog(root)

    if not bl:
        has_md = os.path.isfile(os.path.join(root, "CLAUDE.md"))
        context = (f"[workflow] {name} is not set up with the standard workflow yet "
                   f"(no Backlog.md board{'' if has_md else ', no CLAUDE.md'}). Mention once, briefly, "
                   "that /bootstrap-project sets it up. Don't run it unless the user asks.")
        out = {"systemMessage": f"Workflow: {name} isn't set up yet. Run /bootstrap-project when ready.",
               "hookSpecificOutput": {"hookEventName": "SessionStart", "additionalContext": context}}
        print(json.dumps(out))
        return

    if session_id:
        board.save_snapshot(session_id, root, bl)
    context, short = board.format_board(root, bl)
    print(json.dumps({"systemMessage": short,
                      "hookSpecificOutput": {"hookEventName": "SessionStart", "additionalContext": context}}))


if __name__ == "__main__":
    try:
        main()
    except Exception:
        pass
