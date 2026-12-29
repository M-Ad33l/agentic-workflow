#!/usr/bin/env python3
"""No ticket, no work. Stops code changes that do not belong to a started ticket on the Backlog.md board.

  task_gate.py pretool [--global]   Claude Code PreToolUse hook (JSON on stdin)
  task_gate.py session              Claude Code SessionStart hook: shows the board and this branch's ticket
  task_gate.py git pre-commit       git hook
  task_gate.py git pre-push         git hook (refs on stdin)

A branch belongs to a ticket when its name contains task-<number>, or when a ticket has a line "Branch: <name>".
To change code, commit, push or open a PR, the ticket must be started, with acceptance criteria, a plan and a risk level.
To merge, every criterion must also be ticked and the ticket must record its tests and (unless the risk is low) its
review. On a board with a "CI/CD" status, code changes stop there and merging starts there. The gate can check that these
are recorded, not that they are true. It reads shell commands as text: a script file or an alias that runs git is only
caught by the git hooks.

Python standard library only, no network (except `gh pr view`, to find the branch of a PR being merged).
With --global (the owner's own settings), a git project without tickets is reminded once per session.
"""
import hashlib
import json
import os
import re
import subprocess
import sys
import tempfile
from pathlib import Path

BOARDS = ("backlog", ".backlog")
IGNORE_FILE = Path.home() / ".claude" / "workflow" / "ignore-repos.txt"
EDIT_TOOLS = {"Write", "Edit", "MultiEdit", "NotebookEdit"}
KEYWORDS = {"then", "do", "else", "elif", "if", "while", "until", "!", "{", "}", "builtin", "command"}
RUNNERS = {"sudo", "env", "nice", "time", "timeout", "xargs", "nohup", "exec", "caffeinate", "stdbuf"}
RUNNER_VALUE_FLAGS = {"-u", "-g", "-n", "-s", "-k", "-I", "-P", "-L", "-C", "-S"}
SHELLS = {"bash", "sh", "zsh"}
FOLLOWED = {"add", "commit", "push", "switch", "checkout", "status", "log", "diff", "show", "fetch", "branch", "tag", "remote",
            "rev-parse", "config", "ls-files", "ls-remote", "symbolic-ref", "worktree"}
MAKES_COMMITS = {"commit", "cherry-pick", "am", "revert"}
HARMLESS = {"--help", "--abort", "--quit", "--dry-run"}
GIT_VALUE_FLAGS = {"-C", "-c", "--git-dir", "--work-tree", "--namespace"}
PUSH_VALUE_FLAGS = {"-o", "--push-option", "--receive-pack", "--exec", "--repo"}
UNKNOWN, DOLLAR = "\ue000", "\ue001"  # in a word: output of a command we cannot know; a "$" that is not a variable
REDIRECT = re.compile(r"&>>?|<<<|<<-?|<>|<&|>&|>>|>\||[<>]")


class Refused(Exception):
    """The action is not allowed; the message says why and how to fix it."""


# ---------------------------------------------------------------- git
def git(root, *args):
    try:
        r = subprocess.run(["git", "-C", str(root), *args], capture_output=True, text=True, errors="replace", timeout=10)
    except (OSError, subprocess.SubprocessError):
        return None
    return r.stdout.strip() if r.returncode == 0 else None


def repo_root(path):
    p = Path(path)
    while not p.is_dir():
        if p == p.parent:
            return None
        p = p.parent
    return git(p, "rev-parse", "--show-toplevel")


def current_branch(root):
    name = git(root, "symbolic-ref", "--quiet", "--short", "HEAD")
    if name:
        return name
    for state in ("rebase-merge/head-name", "rebase-apply/head-name"):  # HEAD is detached while a rebase runs
        path = git(root, "rev-parse", "--git-path", state)
        try:
            return (Path(root) / path).read_text().strip().replace("refs/heads/", "", 1)
        except (OSError, TypeError):
            continue
    return None


def default_branches(root):
    head = git(root, "symbolic-ref", "--quiet", "--short", "refs/remotes/origin/HEAD") or ""
    return {"main", "master", head.replace("origin/", "", 1)} - {""}


def never_pushed(root):
    """A new repo: its default branch has to be pushed once before any pull request can exist."""
    return not git(root, "for-each-ref", "--count=1", "refs/remotes")


def slug(root):
    """owner/repo of origin, in lower case."""
    m = re.search(r"[:/]([^/:]+/[^/]+?)(?:\.git)?/?$", git(root, "remote", "get-url", "origin") or "")
    return m.group(1).lower() if m else ""


# ---------------------------------------------------------------- the board
def main_checkout(root):
    """For a worktree, the folder of the main checkout: an older branch may not have the board yet."""
    common = git(root, "rev-parse", "--path-format=absolute", "--git-common-dir")
    return str(Path(common).parent) if common and Path(common).name == ".git" else None


def board_dirs(root):
    found = []
    for base in (root, main_checkout(root)):
        for name in BOARDS:
            d = Path(base) / name if base else None
            if d and (d / "config.yml").is_file() and d not in found:
                found.append(d)
    return found


class Ticket:
    def __init__(self, text):
        self.text, self.folder = text, None
        head = text.split("\n---", 1)[0]
        self.id = self._field(head, "id").upper()
        self.status = self._field(head, "status")
        self.created = self._field(head, "created_date")
        self.updated = self._field(head, "updated_date") or self.created
        body = text.split("<!-- AC:BEGIN -->", 1)[-1].split("<!-- AC:END -->", 1)[0] if "<!-- AC:BEGIN -->" in text else ""
        self.criteria = re.findall(r"^- \[([ xX])\] ", body, re.M)
        plan = re.search(r"<!-- SECTION:PLAN:BEGIN -->(.*?)<!-- SECTION:PLAN:END -->", text, re.S)
        title = re.search(r"^title:[ \t]*(?:[>|]-?[ \t]*\n((?:[ \t]+.*\n?)+)|(.*))", head, re.M)
        self.title = " ".join((title.group(1) or title.group(2) or "").split()).strip("'\"") if title else ""
        self.has_plan = bool(plan and plan.group(1).strip())

    @staticmethod
    def _field(head, name):
        m = re.search(rf"^{name}:\s*(.*)$", head, re.M)
        return m.group(1).strip().strip("'\"") if m else ""

    def line(self, label):
        """The last "Label: value" line in the ticket."""
        found = re.findall(rf"^[ \t]*(?:- )?[*_`]*{label}[*_`]*:[*_`]*[ \t]*(\S.*?)[ \t]*$", self.text, re.M | re.I)
        return found[-1].strip("*_`") if found else ""

    def risk(self):
        return re.split(r"[^a-z]", self.line("Risk").lower())[0]

    def names_branch(self, branch):
        """A line with only "Branch: <name>" links the ticket; bold, code marks and a leading "- " are fine."""
        found = re.findall(r"^[ \t]*(?:- )?[*`]*Branch[*`]*:[*`]*[ \t]*[*`]*([^\s*`]+)[*`]*[ \t]*$", self.text, re.M | re.I)
        return branch in found

    def mentions_branch(self, branch):
        """The branch in a "Branch:" note that is no link: inside a longer line, in a list of names, or as origin/<name>."""
        before = r"(?:\bBranch(?:es)?[*`]*:|^[^\w\n]*Branch(?:es)?\b)[ \t*`]*(?:[\w./-]+[*`]*(?:[ \t]*[,;&+][ \t]*|[ \t]+(?:and|or|/)[ \t]+)[*`]*)*"
        return bool(re.search(rf"{before}(?:origin/)?{re.escape(branch)}(?![\w/-]|\.\w)", self.text, re.M | re.I))


def branch_tickets(root, branch, merging=False):
    """(ticket number in the branch name, the tickets the branch belongs to). A "Branch:" line wins over the name.

    A ticket can exist in this checkout, the main checkout, and on the pushed branch and main: its newest copy counts.
    When merging, no unfinished ticket may be left out: the one in the name counts too, and an unclear link is refused."""
    m = re.search(r"(?:^|[/_-])task-(\d+(?:\.\d+)*)(?![\d.])", branch, re.I)
    wanted = f"TASK-{m.group(1)}" if m else None
    every = []  # every copy that may matter, nearest first
    for d in board_dirs(root):
        for f in sorted([*(d / "tasks").glob("*.md"), *(d / "completed").glob("*.md")]):
            try:
                t = Ticket(f.read_text(encoding="utf-8", errors="replace"))
            except OSError:
                continue
            t.folder = d
            every.append(t)
    claims = lambda t: t.id == wanted or t.names_branch(branch)
    concerns = lambda t: claims(t) or t.mentions_branch(branch)
    for t in every:
        if claims(t) and any(c.id == t.id and c.folder == t.folder and c.created != t.created and claims(c) for c in every):
            raise Refused(f"{t.id} is the number of two different tickets in {t.folder}. Give the newer one a free number first.")
    folders = [f"{b}/{k}" for b in BOARDS for k in ("tasks", "completed")]
    refs = [f"origin/{branch}"] + [f"origin/{b}" for b in sorted(default_branches(root) - {branch})]
    pushed = {ref: {f.split(":", 1)[1]: None for f in (git(root, "grep", "-lzF", "-e", branch, ref, "--", *folders) or "").split("\0") if f}
              for ref in refs}
    for ref, found in pushed.items():
        found.update({path: Ticket(git(root, "show", f"{ref}:{path}") or "") for path in found})
    ids = {wanted} | {t.id for t in [*every, *(t for found in pushed.values() for t in found.values())] if concerns(t)}
    for ref, found in pushed.items():  # the other copies of those tickets, which may no longer name the branch
        for path in (git(root, "ls-tree", "-rz", "--name-only", ref, "--", *folders) or "").split("\0"):
            number = re.search(r"/(task-[\d.]+) [^/]*\.md$", path, re.I)
            if number and number.group(1).upper() in ids and path not in found:
                found[path] = Ticket(git(root, "show", f"{ref}:{path}") or "")
        every += [found[path] for path in sorted(found)]
    # A ticket counts when any copy of it concerns the branch; then its newest copy decides, also one that was reworded.
    # The same number with another creation date is somebody else's ticket: the nearest one that concerns the branch wins.
    first, newest = {}, {}
    for t in [*filter(claims, every), *filter(concerns, every)]:  # a clean link before a mere mention
        first.setdefault(t.id, t.created)
    for t in every:
        if first.get(t.id) == t.created and (t.id not in newest or t.updated > newest[t.id].updated):
            newest[t.id] = t
    linked = [t for t in newest.values() if t.names_branch(branch)]
    if merging:
        names = statuses(root)
        idle = {names[0].lower(), names[-1].lower(), "draft", ""}  # never started, or finished
        for t in newest.values():
            if t.status.lower() == names[-1].lower() or t in linked:
                continue
            if t.id == wanted:
                if linked and t.status.lower() not in idle:
                    linked.append(t)
            elif t.mentions_branch(branch):
                raise Refused(f'Cannot merge: {t.id} mentions "Branch: {branch}" inside a longer line, so it is unclear whether it is part of '
                              f'this merge. If it is, add the line on its own: backlog task edit {t.id} --append-notes "Branch: {branch}". '
                              f"If not, reword that note. {GUIDE}")
    return wanted, linked or [t for t in newest.values() if t.id == wanted]


def statuses(root):
    """The board's status names in order. First is "not started" and last is "finished", as in the Backlog.md CLI."""
    for d in board_dirs(root):
        m = re.search(r"^statuses:\s*\[(.*)\]", (d / "config.yml").read_text(encoding="utf-8", errors="replace"), re.M)
        names = [n.strip().strip("'\"") for n in m.group(1).split(",")] if m else []
        if len(names) > 1:
            return names
    return ["To Do", "In Progress", "Done"]


# ---------------------------------------------------------------- rules
EDIT, COMMIT, PUSH, OPEN_PR, MERGE = ACTIONS = ("edit files", "commit", "push", "open a PR", "merge")
RISKS = ("low", "medium", "med", "high")
GUIDE = "The workflow is in CLAUDE.md. Ticket files under backlog/ can always be written. Do not work around this check."


def status_problem(t, names, action):
    """Why the ticket's status does not allow `action`, one of the ACTIONS below."""
    status, move = t.status.lower(), f'backlog task edit {t.id} -s'
    todo, done = names[0], names[-1]
    if status in (todo.lower(), "draft", ""):
        return f'{t.id} is still "{t.status or todo}". Start it once it is fully written: {move} "In Progress"'
    if status == done.lower():
        return f'{t.id} is "{done}". Reopen it ({move} "In Progress") or create a new ticket'
    if status == "blocked":
        reason = t.line("Blocked on")
        return f'{t.id} is blocked{f" on {reason}" if reason else ""}. Settle that first, then: {move} "In Progress"'
    has_ci = next((n for n in names if n.lower() == "ci/cd"), None)
    if has_ci and action == MERGE and status != "ci/cd":
        return f'{t.id} is "{t.status}". Only tickets in "{has_ci}" are merged: {move} "{has_ci}"'
    if status == "ci/cd" and action in (EDIT, COMMIT):
        return f'{t.id} is in "{t.status}", where code no longer changes. To fix something: {move} "In Progress"'
    return None


def start_problem(t):
    if not t.criteria:
        return f'{t.id} has no acceptance criteria. Add them: backlog task edit {t.id} --ac "..."'
    if not t.has_plan:
        return f'{t.id} has no plan. Add it: backlog task edit {t.id} --plan "..."'
    if t.risk() not in RISKS:
        return f'{t.id} does not say its risk. Add it: backlog task edit {t.id} --append-notes "Risk: low|medium|high"'
    return None


def merge_problem(t, root, branch, head=None):
    if " " in t.criteria:
        return (f"{t.id} has {t.criteria.count(' ')} unticked acceptance criteria. Check each one with evidence, then: "
                f"backlog task edit {t.id} --check-ac <number>")
    tests = t.line("Tests")
    how = f'backlog task edit {t.id} --append-notes "Tests: <command and result> at <commit>"'
    sha = re.search(r"\bat (?:commit )?`?([0-9a-f]{7,40})\b", tests)
    if not sha:
        return f"{t.id} does not record a test run. Run the tests, then: {how}"
    if re.search(r"^\W*fail(s|ed|ure)?\b|\b[1-9]\d* (\w+ )?fail(ed|ures?|ing)\b|\b(1 error|[1-9]\d* errors)\b|\btests? (are|still) fail|\btests failed\b", tests, re.I):
        return f'{t.id} records failing tests ("{tests}"). Fix them, then: {how}'
    heads = [head] if head else [h for h in (f"origin/{branch}", branch)
                                 if git(root, "rev-parse", "--verify", "--quiet", f"{h}^{{commit}}")]
    if not heads or (head and git(root, "cat-file", "-e", f"{head}^{{commit}}") is None):
        return f"The latest commit of {branch} is not in this checkout, so {t.id}'s tests cannot be compared with it. Run git fetch"
    for h in heads:
        changed = git(root, "diff", "--name-only", "--no-renames", sha.group(1), h, "--", ".", ":!backlog", ":!.backlog")
        if changed is None:
            return f"{t.id} says the tests ran at {sha.group(1)}, which is not a commit here. Fetch, or correct it: {how}"
        if changed:
            return f"Code changed after {t.id}'s tests ran at {sha.group(1)}. Run them on the latest commit, then: {how}"
    review = t.line("Review")
    if t.risk() != "low" and (not review or re.match(r"(none|no|n/?a|to ?do|tbd|pending\b.*|not (yet|done)\b.*)\W*$", review, re.I)
                             or re.search(r"(changes requested|requested changes)(?!.*(fixed|resolved|addressed))", review, re.I)):
        return (f"{t.id} is {t.risk()} risk and records no separate review. Have a fresh reviewer read the diff and the criteria "
                f'(not the session that wrote it), then: backlog task edit {t.id} --append-notes "Review: <who, result>"')
    return None


def check(root, branch, action, head=None):
    """Raise Refused unless `branch` belongs to a ticket that allows `action`."""
    if not branch:
        raise Refused(f"Cannot {action}: no branch is checked out. Create one for a ticket: git switch -c task-<number>-<slug>")
    if branch in default_branches(root):
        if git(root, "rev-parse", "--verify", "--quiet", "HEAD") is None:
            return  # the very first commit of a new repo
        if action == PUSH and never_pushed(root):
            return
        raise Refused(f"Cannot {action} on {branch}. Find or create a ticket, then work on its own branch: "
                      f"git switch -c task-<number>-<slug>. {GUIDE}")
    wanted, copies = branch_tickets(root, branch, action == MERGE)
    if not copies:
        if wanted:
            raise Refused(f"Cannot {action}: branch {branch} names {wanted}, which is not on the board. Create the ticket, "
                          f"or use the right number. {GUIDE}")
        raise Refused(
            f"Cannot {action}: branch {branch} has no ticket. Find one (backlog search \"...\" --plain) or create one "
            f'(backlog task create "Title" --ac "..." ), then name the branch task-<number>-<slug>, or link this branch: '
            f'backlog task edit TASK-<number> --append-notes "Branch: {branch}". {GUIDE}')
    names, problem = statuses(root), None
    merging = any((Path(root) / (git(root, "rev-parse", "--git-path", h) or "none")).exists()
                  for h in ("MERGE_HEAD", "rebase-merge", "rebase-apply"))  # settling conflicts with main in CI/CD is fine
    if action == MERGE:  # a batch: every ticket in it must be ready, apart from ones already closed
        copies = [t for t in copies if t.status.lower() != names[-1].lower()] or copies
    for t in copies:
        if merging and t.status.lower() == "ci/cd" and action in (EDIT, COMMIT):
            return
        found = status_problem(t, names, action) or start_problem(t) or (merge_problem(t, root, branch, head) if action == MERGE else None)
        if not found and action != MERGE:
            return
        problem = problem or found
    if not problem:
        return
    raise Refused(f"Cannot {action} yet. {problem}. {GUIDE}")


def only_board(root, branch, whole_tree, adds_board=False):
    """True when everything about to be committed is on the board, and not directly on a default branch."""
    if (branch or current_branch(root)) in default_branches(root) | {None}:
        return False
    files = (git(root, "diff", "--cached", "--name-only", "--no-renames", "-z") or "").split("\0")
    if whole_tree:
        files += (git(root, "diff", "--name-only", "--no-renames", "-z") or "").split("\0")
        files += (git(root, "ls-files", "--others", "--exclude-standard", "-z") or "").split("\0")
    files = [f for f in files if f]
    return all(f.split("/")[0] in BOARDS for f in files) and bool(files or adds_board)


def commit_id(root, name):
    return git(root, "rev-parse", "--verify", "--quiet", f"{name}^{{commit}}")


def all_on_main(root, branch):
    """The branch (or, before it exists, the commit it starts from) has nothing that main on GitHub lacks."""
    head = commit_id(root, f"refs/heads/{branch}") or commit_id(root, "HEAD")
    return bool(head) and any(git(root, "merge-base", "--is-ancestor", head, f"origin/{b}") is not None for b in default_branches(root))


def pushes_only_board(root, branch, action, head=None, remote=None):
    """True when a push or PR would only bring ticket files, so that any ticket can be closed, blocked or added."""
    head = head or commit_id(root, f"refs/heads/{branch}")
    if not head or branch in default_branches(root):
        return False
    mains = [m for m in (commit_id(root, f"refs/remotes/origin/{b}") for b in sorted(default_branches(root))) if m]
    bases = mains + [git(root, "merge-base", m, head) for m in mains]
    if action == PUSH:
        bases.append(remote or commit_id(root, f"refs/remotes/origin/{branch}"))
    for base in filter(None, bases):
        files = [f for f in (git(root, "diff", "--name-only", "--no-renames", "-z", base, head) or "").split("\0") if f]
        if files and all(f.split("/")[0] in BOARDS for f in files):
            return True
    return False


# ---------------------------------------------------------------- which repo
def ignored(root):
    try:
        lines = IGNORE_FILE.read_text(encoding="utf-8").splitlines()
    except OSError:
        return False
    paths = [line.split("#", 1)[0].strip() for line in lines]
    roots = {os.path.realpath(root), os.path.realpath(main_checkout(root) or root)}
    return any(p and os.path.realpath(os.path.expanduser(p)) in roots for p in paths)


def has_board(root):
    if board_dirs(root):
        return True
    return any(git(root, "cat-file", "-e", f"origin/{b}:{n}/config.yml") is not None
               for b in default_branches(root) for n in BOARDS)


def has_tickets(root):
    if any(next((d / k).glob("*.md"), None) for d in board_dirs(root) for k in ("tasks", "completed")):
        return True
    return any(git(root, "ls-tree", "--name-only", f"origin/{b}", f"{n}/tasks/") for b in default_branches(root) for n in BOARDS)


def has_own_gate(root):
    """This session's project runs its own copy of this check already."""
    project = os.environ.get("CLAUDE_PROJECT_DIR")
    return bool(project and os.path.realpath(project) == os.path.realpath(root) and
                Path(root, ".claude", "hooks", "task_gate.py").is_file())


# ---------------------------------------------------------------- reading a shell command
def lex(s, i=0, closer=""):
    """Split shell text into ("word", text), ("op", char), ("sub", items) for $(...) and `...`, and ["body", text] for a
    here-document. Drops comments, redirections and quotes. Returns (items, index after `closer`)."""
    out, word, drop, waiting, opened, n = [], None, False, [], 0, len(s)

    def end():
        nonlocal word, drop
        if word is not None:
            if not drop:
                out.append(("word", "".join(word)))
            word, drop = None, False

    def substitution(i):
        """At "$(" or a backtick: read it whole. Returns the index after it."""
        if s.startswith("$((", i):
            j = s.find("))", i)
            if j < 0:
                raise ValueError("unclosed $((")
            return j + 2
        if s[i] == "`":
            j = i + 1
            while j < n and s[j] != "`":
                j += 2 if s[j] == "\\" else 1
            if j >= n:
                raise ValueError("unclosed backtick")
            out.append(("sub", lex(s[i + 1:j].replace("\\`", "`"))[0]))
            return j + 1
        items, j = lex(s, i + 2, ")")
        out.append(("sub", items))
        return j

    while i < n:
        c = s[i]
        if c == "\\":
            if s[i + 1:i + 2] != "\n":
                word = word if word is not None else []
                word.append(s[i + 1:i + 2].replace("$", DOLLAR))
            i += 2
        elif s.startswith("$'", i):
            j = i + 2
            while j < n and s[j] != "'":
                j += 2 if s[j] == "\\" else 1
            if j >= n:
                raise ValueError("unclosed quote")
            word = word if word is not None else []
            word.append(s[i + 2:j].replace("$", DOLLAR))
            i = j + 1
        elif s.startswith("${", i) and "}" in s[i:i + 500]:
            j = s.index("}", i) + 1
            word = word if word is not None else []
            word.append(s[i:j])
            i = j
        elif c == "'":
            j = s.index("'", i + 1)
            word = word if word is not None else []
            word.append(s[i + 1:j].replace("$", DOLLAR))
            i = j + 1
        elif c == '"':
            word, i = word if word is not None else [], i + 1
            while s[i:i + 1] != '"':
                if i >= n:
                    raise ValueError("unclosed quote")
                if s[i] == "\\" and s[i + 1:i + 2] in ("$", "`", '"', "\\", "\n"):
                    word.append({"$": DOLLAR, "\n": ""}.get(s[i + 1], s[i + 1]))
                    i += 2
                elif s[i] == "`" or s.startswith("$(", i):
                    i = substitution(i)
                    word.append(UNKNOWN)
                else:
                    word.append(s[i])
                    i += 1
            i += 1
        elif c == "`" or s.startswith("$(", i):
            i = substitution(i)
            word = word if word is not None else []
            word.append(UNKNOWN)
        elif c == "#" and word is None:
            j = s.find("\n", i)
            i = j if j >= 0 else n
        elif c == "\n":
            end()
            out.append(("op", ";"))
            i += 1
            for item, tag, dash in waiting:
                lines = []
                while i < n:
                    j = s.find("\n", i)
                    j = n if j < 0 else j
                    line = s[i:j].lstrip("\t") if dash else s[i:j]
                    if line == tag or (closer and line.rstrip() == tag + closer):
                        i = i + s[i:j].index(tag) + len(tag)
                        break
                    lines.append(line)
                    i = j + 1
                item[1] = "\n".join(lines)
            waiting = []
        elif c in " \t\r":
            end()
            i += 1
        elif s.startswith(("<(", ">("), i):
            items, i = lex(s, i + 2, ")")
            out.append(("sub", items))
            word = (word or []) + [UNKNOWN]
        elif c in "<>" or s.startswith("&>", i):
            op = REDIRECT.match(s, i).group()
            if word is not None and "".join(word).isdigit():
                word = None  # the 2 of 2>
            end()
            i += len(op)
            if op in ("<<", "<<-"):
                m = re.compile(r"[ \t]*(?:'([^'\n]*)'|\"([^\"\n]*)\"|\\?([^\s;&|()<>'\"]+))").match(s, i)
                if not m:
                    raise ValueError("bad here-document")
                item = ["body", ""]
                out.append(item)
                waiting.append((item, next(g for g in m.groups() if g is not None), op == "<<-"))
                i = m.end()
            else:
                while s[i:i + 1] in (" ", "\t"):
                    i += 1
                drop = True
        elif c in ";&|()":
            end()
            drop = False
            if c == ")" and closer and not opened:
                return out, i + 1
            opened += (c == "(") - (c == ")" and opened > 0)
            out.append(("op", c))
            i += 1
        else:
            word = word if word is not None else []
            word.append(c)
            i += 1
    end()
    if closer:
        raise ValueError("unclosed $(")
    return out, i


class Shell:
    """What is known while walking through a command: the folder, variables, and branches switched to on the way."""
    def __init__(self, cwd, makes_repo):
        self.cwd, self.before, self.makes_repo, self.values, self.switched = cwd, cwd, makes_repo, {}, {}
        self.adds, self.tags, self.guessed, self.mixed, self.others = [], set(), False, False, False

    def expand(self, word):
        known = lambda m: self.values.get(m.group(1) or m.group(2), os.environ.get(m.group(1) or m.group(2), m.group(0)))
        return re.sub(r"\$(?:(\w+)|\{(\w+)\})", known, word)

    def folder(self, path):
        """Where `cd path` goes. None: a folder we cannot know, in a command that also makes a new repo."""
        if path == "-":
            return self.before
        if unknown(path):
            self.guessed = True
            return None if self.makes_repo else self.cwd
        return os.path.join(self.cwd, os.path.expanduser(path)) if self.cwd or os.path.isabs(path) else None

    def cd(self, path):
        self.before, self.cwd = self.cwd, self.folder(path)


def unknown(word):
    return "$" in word or UNKNOWN in word or "@{" in word


class Gate:
    def __init__(self, session, is_global):
        self.session, self.is_global, self.ticket_commit = session, is_global, None

    def applies(self, root, action):
        if not root or ignored(root):
            return False
        if self.is_global and has_own_gate(root):
            return False
        if has_board(root) and (has_tickets(root) or not self.is_global):
            return True
        if self.is_global and git(root, "remote"):
            self.remind_once(root, action)
        return False

    def remind_once(self, root, action):
        key = hashlib.sha256(f"{self.session}|{root}".encode()).hexdigest()[:24]
        seen = Path(tempfile.gettempdir()) / f"task-gate-{os.getuid()}-{key}"
        try:
            seen.touch(exist_ok=False)
        except OSError:
            return
        raise Refused(f"{os.path.basename(root)} has no ticket board, or an empty one, so work here is not tracked. Tell the user, and offer "
                      f"/bootstrap-project or a first ticket. This is asked once per session: if the user says to go on "
                      f"without one, repeat the action to {action}.")

    def edit(self, path, cwd):
        path = os.path.join(cwd, os.path.expanduser(path))
        root = repo_root(os.path.dirname(path))
        if not root:
            return
        rel = os.path.relpath(os.path.realpath(path), os.path.realpath(root))
        if rel.split(os.sep)[0] in BOARDS or git(root, "check-ignore", "-q", rel) is not None:
            return
        if self.applies(root, EDIT):
            check(root, current_branch(root), EDIT)

    def branch(self, cwd, branch, action, whole_tree=True, adds_board=False, source=None, mixed=False):
        """`source`: the commit pushed, if not the branch itself. `mixed`: the command also changes files or commits in
        ways not followed here, so the exception for ticket files does not apply."""
        root = repo_root(cwd)
        if not self.applies(root, action):
            return
        branch = branch or current_branch(root)
        if branch and not mixed:
            if action == COMMIT:
                if only_board(root, branch, whole_tree, adds_board):
                    self.ticket_commit = branch
                    return
                self.ticket_commit = None
            elif pushes_only_board(root, branch, action, source):
                return
            elif self.ticket_commit == branch and not source and all_on_main(root, branch):
                return  # "commit the ticket && push": the only new commit is the one just judged
        try:
            check(root, branch, action)
        except Refused as r:
            raise Refused(f"{r} (If only ticket files changed, run these git commands one at a time.)") if mixed else r

    def merge_pr(self, cwd, selector, repo=None):
        """`selector` is a PR number, link or branch, or empty for the current branch's PR."""
        root = repo_root(cwd)
        link = re.search(r"([^/]+/[^/]+)/pull/(\d+)", selector)
        if link:
            repo, selector = link.groups()
        if not self.applies(root, MERGE) or (repo and repo.lower() != slug(root)):
            return
        branch = head = None
        try:
            r = subprocess.run(["gh", "pr", "view", *([selector] if selector else []), "--json", "headRefName,headRefOid"],
                               cwd=root, capture_output=True, text=True, timeout=15)
            if r.returncode == 0:
                found = json.loads(r.stdout)
                branch, head = found["headRefName"], found["headRefOid"]
        except (OSError, subprocess.SubprocessError, ValueError, KeyError, TypeError):
            pass
        if not branch and selector:
            raise Refused(f"Cannot merge {selector}: its branch could not be looked up with gh, so its ticket is unknown.")
        check(root, branch or current_branch(root), MERGE, head)

    # ------------------------------------------------------------ shell commands
    def shell(self, command, cwd, state=None, depth=0):
        if not re.search(r"\b(git|gh)\b", command) or depth > 5:
            return
        state = state or Shell(cwd, bool(re.search(r"\bgit\b[^;&|\n]{0,80}\b(init|clone|worktree add)\b", command)))
        try:
            items, _ = lex(command)
        except ValueError:  # unbalanced quotes. The shell still runs the whole lines before them: read those as usual
            lines = command.split("\n")
            for n in range(min(len(lines) - 1, 200), 0, -1):
                try:
                    lex("\n".join(lines[:n]))
                except ValueError:
                    continue
                self.shell("\n".join(lines[:n]), cwd, state, depth + 1)
                command, cwd = "\n".join(lines[n:]), state.cwd or cwd
                break
            # judge the rest by its words alone
            if re.search(r"(^|[;&|(\n])\s*(git\b[^;&|\n]{0,200}\s(commit|push)\b|gh\s+pr\s+create\b)", command):
                self.branch(cwd, None, COMMIT)
            if re.search(r"\bgh\s+pr\s+merge\b", command):
                self.merge_pr(cwd, "")
            return
        try:
            self.run(items, state, depth)
        except Refused as r:
            if state.guessed:
                raise Refused(f"{r} (The folder in this command could not be worked out, so the session's folder was judged. "
                              "If you meant another one, repeat it with the folder written out.)")
            if re.search(r"\bbacklog\b.{0,80}\btask\b.{0,80}\b(edit|create)\b", command, re.S):
                raise Refused(f"{r} (This was judged before the command ran: if it also fixes the ticket, run that part on its own first.)")
            raise

    def run(self, items, state, depth):
        words, bodies, folders = [], [], []
        for kind, value in [*items, ("op", ";")]:
            if kind == "sub":
                here = state.cwd, state.before
                self.run(value, state, depth)
                state.cwd, state.before = here
            elif kind == "body":
                bodies.append(value)
            elif kind == "word":
                words.append(state.expand(value))
            else:
                self.simple(words, bodies, state, depth)
                words, bodies = [], []
                if value == "(":
                    folders.append((state.cwd, state.before))
                elif value == ")" and folders:
                    state.cwd, state.before = folders.pop()

    def simple(self, words, bodies, state, depth):
        """Judge one simple command."""
        words = list(words)
        while words:
            m = re.match(r"^(\w+)=(.*)$", words[0], re.S)
            if m:
                state.values[m.group(1)] = m.group(2)
            elif os.path.basename(words[0]) in RUNNERS:
                words.pop(0)
                while words and (words[0].startswith("-") or re.match(r"^\d+(\.\d+)?[smhd]?$|^\w+=", words[0])):
                    if words.pop(0) in RUNNER_VALUE_FLAGS and words and os.path.basename(words[0]) not in {"git", "gh"} | SHELLS:
                        words = words[1:]
                continue
            elif words[0] not in KEYWORDS:
                break
            words.pop(0)
        if not words:
            return
        name, args = os.path.basename(words[0]), words[1:]
        plain = [a for a in args if not a.startswith("-") or a == "-"]
        if name in ("export", "local", "declare", "readonly"):
            state.values.update(a.split("=", 1) for a in plain if "=" in a)
        elif name in ("cd", "pushd"):
            state.cd(plain[0] if plain else str(Path.home()))
        elif name == "eval":
            self.shell(" ".join(args), state.cwd, state, depth + 1)
        elif name in SHELLS:
            c = next((i for i, a in enumerate(args) if re.match(r"^-[a-z]*c[a-z]*$", a)), None)
            here = state.cwd, state.before
            for text in ([a for a in args[c + 1:] if not a.startswith("-")][:1] if c is not None else [] if plain else bodies):
                self.shell(text.replace(DOLLAR, "$"), state.cwd, state, depth + 1)
            state.cwd, state.before = here
        elif name == "git":
            self.git_command(args, state)
        elif name == "gh":
            if state.cwd and os.path.isdir(state.cwd):
                self.gh_command(args, state)
        else:
            state.others = True  # may change files before a later `git add -A`

    def git_command(self, args, state):
        cwd = state.cwd
        while args and args[0].startswith("-"):
            flag, args = args[0], args[1:]
            if flag in GIT_VALUE_FLAGS and args:
                if flag == "-C":
                    cwd = state.folder(args[0])
                args = args[1:]
        if not args or not cwd or not os.path.isdir(cwd):  # a folder this command is about to make: a new repo or clone
            return
        sub, rest = args[0], args[1:]
        root = repo_root(cwd)
        if sub not in FOLLOWED:
            state.mixed = True
        if sub in ("switch", "checkout") and "--" not in rest:
            new = flag_value(rest, "-c", "-C", "-b", "-B", "--create", "--orphan")
            plain = [a for a in rest if not a.startswith("-")]
            old = plain[0] if len(plain) == 1 else None  # more words: files are checked out, not a branch
            if new and not unknown(new):
                state.switched[root] = new
                mains = default_branches(root) if root else set()
                if set(plain) - {new, "HEAD"} - mains - {f"origin/{b}" for b in mains}:
                    state.mixed = True  # it starts from another branch, which may hold code
            elif not old:
                state.mixed = True
            elif root and any(git(root, "rev-parse", "--verify", "--quiet", r + old) for r in ("refs/heads/", "refs/remotes/origin/")):
                state.switched[root] = old
            else:
                state.mixed = True
        elif sub in ("switch", "checkout"):
            state.mixed = True
        elif sub == "tag":
            state.tags |= {a for a in rest if not a.startswith("-")}
        elif sub == "add":
            state.adds += rest
        elif HARMLESS & set(rest):
            return
        elif sub in MAKES_COMMITS:
            everything = any(re.match(r"^(--all|-[a-zA-Z]*a[a-zA-Z]*)$", a) for a in rest) or sub != "commit"
            adds_board = bool(state.adds) and all(re.sub(r"^\./", "", a).split("/")[0] in BOARDS for a in state.adds)
            everything |= bool(state.adds) and not adds_board
            plain_paths = "--" in rest or any(os.path.exists(os.path.join(cwd, a)) for a in rest if not a.startswith("-"))
            self.branch(cwd, state.switched.get(root), COMMIT, everything or plain_paths, adds_board, mixed=state.mixed or sub != "commit" or (everything and state.others))
        elif sub == "push" and root:
            for branch, source in pushed_branches(root, rest):
                if branch not in state.tags:
                    self.branch(cwd, branch or state.switched.get(root), PUSH, source=source, mixed=state.mixed)

    def gh_command(self, args, state):
        cwd, root = state.cwd, repo_root(state.cwd)
        repo = flag_value(args, "--repo", "-R")
        if repo:
            args = [a for i, a in enumerate(args) if a not in ("--repo", "-R") and not a.startswith("--repo=")
                    and not (i and args[i - 1] in ("--repo", "-R"))]
            repo = None if unknown(repo) else "/".join(repo.split("/")[-2:])
        if "--help" in args or (repo and root and repo.lower() != slug(root)):
            return
        if args[:2] in (["pr", "create"], ["pr", "new"]):
            head = flag_value(args, "--head", "-H")
            if "--dry-run" not in args:
                self.branch(cwd, state.switched.get(root) if not head or unknown(head) else head.split(":")[-1], OPEN_PR, mixed=state.mixed)
        elif args[:2] == ["pr", "merge"] and "--disable-auto" not in args:
            taken = {flag_value(args, *f) for f in (("--body", "-b"), ("--subject", "-t"), ("--body-file", "-F"),
                                                    ("--match-head-commit",), ("--author-email", "-A"))}
            plain = [a for a in args[2:] if not a.startswith("-") and a not in taken and not unknown(a)]
            self.merge_pr(cwd, plain[0] if plain else "", repo)
        elif args[:1] == ["api"]:
            text = " ".join(args)
            m = re.search(r"repos/([^/\s]+/[^/\s]+)/pulls/(\d+)/merge\b", text)
            if m:
                self.merge_pr(cwd, m.group(2), None if "{" in m.group(1) or unknown(m.group(1)) else m.group(1))
            elif re.search(r"mergePullRequest|enablePullRequestAutoMerge|pulls/\S+/merge\b", text):
                self.merge_pr(cwd, "")


def flag_value(args, *names):
    for i, a in enumerate(args):
        for n in names:
            if a == n and i + 1 < len(args):
                return args[i + 1]
            if n.startswith("--") and a.startswith(n + "="):
                return a[len(n) + 1:]
    return None


def pushed_branches(root, args):
    """(branch, commit pushed to it) for each branch a `git push` updates. Branch None means the current one, commit None
    the branch's own. Tags and deletions change no code."""
    if {"--delete", "-d"} & set(args):
        return []
    plain, skip = [], False
    for a in args:
        if skip:
            skip = False
        elif a in PUSH_VALUE_FLAGS:
            skip = True
        elif not a.startswith("-"):
            plain.append(a)
    if {"--all", "--branches", "--mirror"} & set(args):
        return [(b, None) for b in (git(root, "for-each-ref", "--format=%(refname:short)", "refs/heads") or "").split()]
    if len(plain) < 2:
        return [] if "--tags" in args else [(None, None)]
    out, specs = [], plain[1:]
    while specs:
        spec = specs.pop(0)
        if spec == "tag":
            specs = specs[1:]
            continue
        src, _, dst = spec.lstrip("+").partition(":")
        name = dst or src
        if (":" in spec and not src) or name.startswith("refs/tags/"):
            continue
        name = name.replace("refs/heads/", "", 1)
        if not dst and git(root, "rev-parse", "--verify", "--quiet", f"refs/tags/{name}") and \
                not git(root, "rev-parse", "--verify", "--quiet", f"refs/heads/{name}"):
            continue
        source = (commit_id(root, src) or "unknown") if dst and not unknown(src) else None
        out.append((None if name in ("HEAD", "@") or unknown(name) else name, source))
    return out


# ---------------------------------------------------------------- entry points
def pretool(data, is_global):
    tool, given = data.get("tool_name") or "", data.get("tool_input") or {}
    cwd = data.get("cwd") or os.getcwd()
    gate = Gate(data.get("session_id") or "", is_global)
    short = tool.rsplit("__", 1)[-1]
    if tool in EDIT_TOOLS or short in ("write_file", "edit_block"):
        path = given.get("file_path") or given.get("notebook_path") or given.get("path")
        if path:
            gate.edit(path, cwd)
    elif tool == "Bash" or short in ("run_in_terminal", "start_process", "interact_with_process"):
        command = given.get("command") or given.get("input") or ""
        gate.shell(command if isinstance(command, str) else " ".join(map(str, command)), given.get("cwd") or cwd)
    elif short == "set_auto_merge":
        if given.get("enabled"):
            gate.merge_pr(cwd, str(given.get("url") or ""))
    elif short == "bb_post":
        m = re.search(r"repositories/([^/]+/[^/]+)/pullrequests(/\d+/merge)?/?$", str(given.get("path")))
        if m and m.group(1).lower() == slug(cwd):
            source = (((given.get("body") or {}).get("source") or {}).get("branch") or {}).get("name")
            if m.group(2):  # a Bitbucket PR's branch cannot be looked up from here: judge the one checked out
                gate.merge_pr(cwd, "")
            else:
                gate.branch(cwd, source, OPEN_PR)
    elif short in ("create_or_update_file", "push_files", "delete_file", "create_pull_request", "merge_pull_request",
                   "enable_pr_auto_merge"):
        if f"{given.get('owner')}/{given.get('repo')}".lower() != slug(cwd):
            return  # another repo: its board cannot be read from here
        if short in ("merge_pull_request", "enable_pr_auto_merge"):
            gate.merge_pr(cwd, str(given.get("pullNumber") or given.get("pull_number") or given.get("pull_request_number") or ""))
        elif short == "create_pull_request":
            gate.branch(cwd, (given.get("head") or "").split(":")[-1], OPEN_PR)
        else:
            files = [f.get("path") for f in given.get("files") or [] if isinstance(f, dict)] or [given.get("path")]
            ticket_only = all(str(f).lstrip("/").split("/")[0] in BOARDS and ".." not in str(f) for f in files)
            if not ticket_only or given.get("branch") in default_branches(cwd) | {None}:
                gate.branch(cwd, given.get("branch"), PUSH, mixed=True)


def session_text(cwd):
    root = repo_root(cwd)
    if not root or not has_board(root) or ignored(root):
        return ""
    branch, names = current_branch(root), statuses(root)
    try:
        check(root, branch, EDIT)
        _, copies = branch_tickets(root, branch)
        now = f"Branch {branch} belongs to {copies[0].id}."
    except Refused as r:
        now = str(r)
    active = sorted({(t.id, f"{t.title} ({t.status})") for d in board_dirs(root) for t in
                     (Ticket(f.read_text(errors="replace")) for f in (d / "tasks").glob("*.md"))
                     if t.status.lower() not in (names[0].lower(), names[-1].lower())}, key=lambda x: int(re.sub(r"\D", "", x[0]) or 0))
    lines = "\n".join(f"  - {i} {title}" for i, title in active)
    return (f"[ticket gate] {now}\nNot finished:\n{lines}\n"
            "Order of work: ticket with criteria and plan, branch, build, tests, separate review for medium and high risk, PR, "
            "merge, live check, vault notes and log, ticket Done. Finish a merged ticket's closing steps before starting another.")


def git_hook(name):
    root = repo_root(os.getcwd())
    if not root or not has_board(root):
        return
    if name == "pre-commit":
        if not only_board(root, None, whole_tree=False):
            check(root, current_branch(root), COMMIT)
    elif name == "pre-push":
        for line in sys.stdin.read().splitlines():
            parts = line.split()
            if len(parts) == 4 and parts[2].startswith("refs/heads/") and set(parts[1]) != {"0"}:
                branch = parts[2].replace("refs/heads/", "", 1)
                known = git(root, "cat-file", "-e", parts[3]) is not None
                if not pushes_only_board(root, branch, PUSH, parts[1], parts[3] if known else None):
                    check(root, branch, PUSH)


def main(argv):
    mode = argv[1] if len(argv) > 1 else ""
    if mode not in ("session", "pretool") and argv[1:3] not in (["git", "pre-commit"], ["git", "pre-push"]):
        print(f"[ticket gate] unknown mode {' '.join(argv[1:3])!r}: use session, pretool, git pre-commit or git pre-push", file=sys.stderr)
        return 2
    if mode == "git":
        try:
            git_hook(argv[2])
        except Refused as r:
            print(f"[ticket gate] {r}", file=sys.stderr)
            return 1
        return 0
    try:
        data = json.load(sys.stdin)
    except ValueError:
        return 0  # not a tool call
    if mode == "session":
        text = session_text(data.get("cwd") or os.getcwd())
        if text:
            print(json.dumps({"hookSpecificOutput": {"hookEventName": "SessionStart", "additionalContext": text}}))
    elif mode == "pretool":
        is_global, reason = "--global" in argv, None
        try:
            pretool(data, is_global)
        except Refused as r:
            reason = str(r)
        except Exception as e:  # a bug here: never stop every project for it, but do not let this one through unseen
            if is_global:
                print(json.dumps({"systemMessage": f"[ticket gate] check failed, action allowed: {e!r}"}))
            else:
                reason = f"The ticket check itself failed ({e!r}). Tell the user; do not work around it."
        if reason:
            print(json.dumps({"hookSpecificOutput": {"hookEventName": "PreToolUse", "permissionDecision": "deny",
                                                     "permissionDecisionReason": f"[ticket gate] {reason}"}}))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
