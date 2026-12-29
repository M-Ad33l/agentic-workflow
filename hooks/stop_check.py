#!/usr/bin/env python3
"""Stop hook: once per session, if code changed since the session started but
no Backlog.md task changed, ask Claude to update the task (or say none is needed).

Only acts in repos that are set up and only when SessionStart recorded a snapshot.
"""
import json
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.realpath(__file__)), "..", "lib"))
import board  # noqa: E402

REASON = (
    "[workflow] Code changed in this session but no Backlog task was updated. "
    "If the work belongs to a task, update it now with the backlog CLI: status, "
    "--append-notes (what changed, what's left, next step), and --plan if the approach changed. "
    "If it is exploratory or too small for a task, say so in one line. Then finish your reply."
)


def main():
    try:
        data = json.load(sys.stdin)
    except ValueError:
        return
    if data.get("stop_hook_active"):
        return
    session_id = data.get("session_id")
    cwd = data.get("cwd") or os.getcwd()
    if not session_id:
        return
    root = board.repo_root(cwd)
    if not root or board.is_ignored(root):
        return
    bl = board.find_backlog(root)
    snap = board.load_snapshot(session_id)
    if not bl or not snap or snap.get("nudged") or snap.get("root") != root:
        return

    work, blog = board.fingerprints(root, bl, snap.get("base"))
    if work != snap.get("work") and blog == snap.get("backlog"):
        snap["nudged"] = True
        board.write_snapshot(session_id, snap)
        print(json.dumps({"decision": "block", "reason": REASON}))


if __name__ == "__main__":
    try:
        main()
    except Exception:
        pass
