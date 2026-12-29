"""Shared helpers for the Claude workflow scripts: Backlog.md board parsing,
git state and per-session snapshots. Standard library only, no network.

Used by hooks/ (SessionStart, Stop, status line) and bin/ (workflow-status).
"""
from __future__ import annotations

import hashlib
import json
import os
import re
import subprocess
import time
from pathlib import Path

WORKFLOW_DIR = Path(os.path.realpath(__file__)).parent.parent
STATE_DIR = Path.home() / ".claude" / "workflow-state"
IGNORE_FILE = WORKFLOW_DIR / "ignore-repos.txt"
BACKLOG_DIRS = ("backlog", ".backlog")
PRIORITY_ORDER = {"high": 0, "medium": 1, "low": 2}


# ---------------------------------------------------------------- git

def git(args, cwd, timeout=10):
    """Run git and return stdout as text, or None on any failure."""
    try:
        r = subprocess.run(["git", *args], cwd=cwd, capture_output=True, timeout=timeout)
    except Exception:
        return None
    if r.returncode != 0:
        return None
    return r.stdout.decode("utf-8", "replace")


def repo_root(cwd):
    out = git(["rev-parse", "--show-toplevel"], cwd)
    return out.strip() if out else None


def git_state(root):
    branch = (git(["rev-parse", "--abbrev-ref", "HEAD"], root) or "").strip() or "no commits"
    porcelain = git(["status", "--porcelain"], root, timeout=20) or ""
    dirty = sum(1 for line in porcelain.splitlines() if line.strip())
    log = (git(["log", "-3", "--format=%h %s (%cr)"], root) or "").strip().splitlines()
    last = (git(["log", "-1", "--format=%cs"], root) or "").strip()
    return {"branch": branch, "dirty": dirty, "log": log, "last_commit": last}


# ---------------------------------------------------------------- ignore list

def _norm(p):
    return os.path.realpath(os.path.expanduser(p.strip()))


def is_ignored(root):
    try:
        lines = IGNORE_FILE.read_text(encoding="utf-8").splitlines()
    except OSError:
        return False
    target = _norm(root)
    for line in lines:
        line = line.split("#", 1)[0].strip()
        if line and _norm(line) == target:
            return True
    return False


# ---------------------------------------------------------------- backlog

def find_backlog(root):
    """Return the Backlog.md folder (Path) for a repo, or None if not set up."""
    for d in BACKLOG_DIRS:
        p = Path(root) / d
        if (p / "config.yml").is_file():
            return p
    return None


def _unquote(v):
    v = v.strip()
    if len(v) >= 2 and v[0] == v[-1] and v[0] in "'\"":
        v = v[1:-1]
    return v


def read_statuses(bl):
    try:
        txt = (bl / "config.yml").read_text(encoding="utf-8", errors="replace")
    except OSError:
        txt = ""
    m = re.search(r"^statuses:\s*\[(.*)\]\s*$", txt, re.M)
    if m:
        items = re.findall(r'"[^"]*"|\'[^\']*\'|[^,]+', m.group(1))
        vals = [_unquote(x) for x in items if _unquote(x)]
        if len(vals) >= 2:
            return vals
    return ["To Do", "In Progress", "Done"]


def parse_task(path):
    """Read the YAML front matter keys we need from a Backlog.md task file."""
    meta = {}
    try:
        with open(path, encoding="utf-8", errors="replace") as f:
            if f.readline().strip() != "---":
                return None
            for line in f:
                if line.strip() == "---":
                    break
                m = re.match(r"^([A-Za-z_]+):\s*(.*)$", line)
                if m:
                    meta[m.group(1)] = _unquote(m.group(2))
    except OSError:
        return None
    if not meta.get("id"):
        return None
    meta["path"] = str(path)
    return meta


def _id_key(task):
    nums = re.findall(r"\d+", task.get("id", ""))
    return tuple(int(n) for n in nums) or (0,)


def _priority_key(task):
    return (PRIORITY_ORDER.get(task.get("priority", "").lower(), 3), _id_key(task))


def board(bl):
    statuses = read_statuses(bl)
    todo_status, done_status = statuses[0], statuses[-1]
    tasks = [t for t in (parse_task(p) for p in sorted((bl / "tasks").glob("*.md"))) if t]
    todo = [t for t in tasks if (t.get("status") or todo_status) == todo_status]
    done = [t for t in tasks if t.get("status") == done_status]
    active = [t for t in tasks if t.get("status") and t.get("status") not in (todo_status, done_status)]
    return {
        "todo_status": todo_status,
        "done_status": done_status,
        "active": sorted(active, key=_priority_key),
        "todo": sorted(todo, key=_priority_key),
        "done": sorted(done, key=lambda t: t.get("updated_date") or t.get("created_date") or "", reverse=True),
    }


def fmt_task(t):
    pr = t.get("priority")
    return f"{t['id']} {t.get('title', '')}" + (f" [{pr}]" if pr else "")


def format_board(root, bl, max_todo=5):
    """Return (context text for Claude, one-line summary for the user)."""
    b, g = board(bl), git_state(root)
    name = os.path.basename(root)
    lines = [f"[workflow] Board for {name} (branch {g['branch']})"]
    if b["active"]:
        lines.append(f"In progress ({len(b['active'])}):")
        lines += [f"  - {fmt_task(t)}" + ("" if t.get("status") == "In Progress" else f" ({t.get('status')})") for t in b["active"]]
    else:
        lines.append("In progress: none")
    if b["todo"]:
        shown = b["todo"][:max_todo]
        lines.append(f"Next up ({len(shown)} of {len(b['todo'])} {b['todo_status']}, by priority):")
        lines += [f"  - {fmt_task(t)}" for t in shown]
    else:
        lines.append(f"{b['todo_status']}: none")
    latest = f" (latest: {fmt_task(b['done'][0])})" if b["done"] else ""
    lines.append(f"{b['done_status']}: {len(b['done'])}{latest}")
    lines.append(f"Uncommitted changes: {g['dirty']} path" + ("" if g["dirty"] == 1 else "s"))
    if g["log"]:
        lines.append("Recent commits: " + " | ".join(g["log"]))
    lines.append("Before task work run `backlog instructions overview`; wrap up with /handoff.")
    short = (f"{name}: {len(b['active'])} in progress · {len(b['todo'])} to do · "
             f"{len(b['done'])} done · {g['dirty']} uncommitted")
    return "\n".join(lines), short


# ---------------------------------------------------------------- session snapshots (Stop hook)

def _hash_git(args, root):
    h = hashlib.sha256()
    try:
        p = subprocess.Popen(["git", *args], cwd=root, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL)
        for chunk in iter(lambda: p.stdout.read(65536), b""):
            h.update(chunk)
        p.wait(timeout=30)
    except Exception:
        return "error"
    return h.hexdigest()


def _untracked_sig(root, spec):
    out = git(["ls-files", "--others", "--exclude-standard", "-z", "--", *spec], root, timeout=30) or ""
    h = hashlib.sha256()
    for name in sorted(n for n in out.split("\0") if n):
        try:
            st = os.stat(os.path.join(root, name))
            h.update(f"{name}\0{st.st_size}\0{int(st.st_mtime)}\n".encode())
        except OSError:
            h.update(f"{name}\0missing\n".encode())
    return h.hexdigest()


def fingerprints(root, bl, base):
    """Fingerprint (work outside backlog/, backlog/) relative to commit `base`."""
    rel = os.path.relpath(bl, root)

    def fp(spec):
        diff_args = ["diff", "--no-ext-diff", "--no-color", "--binary"]
        diff = _hash_git(diff_args + ([base] if base else []) + ["--", *spec], root)
        staged = "" if base else _hash_git(diff_args + ["--cached", "--", *spec], root)
        return f"{diff}:{staged}:{_untracked_sig(root, spec)}"

    return fp([".", f":(exclude){rel}"]), fp([rel])


def _snapshot_path(session_id):
    return STATE_DIR / (re.sub(r"[^A-Za-z0-9_-]", "_", session_id) + ".json")


def load_snapshot(session_id):
    try:
        return json.loads(_snapshot_path(session_id).read_text())
    except (OSError, ValueError):
        return None


def save_snapshot(session_id, root, bl):
    """Record the starting state once per session (kept across resume/compact)."""
    old = load_snapshot(session_id)
    if old and old.get("root") == root:
        return
    base = (git(["rev-parse", "HEAD"], root) or "").strip() or None
    work, blog = fingerprints(root, bl, base)
    write_snapshot(session_id, {"root": root, "base": base, "work": work, "backlog": blog,
                                "nudged": False, "ts": time.time()})


def write_snapshot(session_id, data):
    STATE_DIR.mkdir(parents=True, exist_ok=True)
    _snapshot_path(session_id).write_text(json.dumps(data))


def cleanup_state(max_age_days=7):
    cutoff = time.time() - max_age_days * 86400
    try:
        for p in STATE_DIR.glob("*.json"):
            if p.stat().st_mtime < cutoff:
                p.unlink()
    except OSError:
        pass
