"""Run: python3 tests/test_task_gate.py"""
import json
import os
import subprocess
import sys
import tempfile
import unittest
import uuid
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

GATE = Path(__file__).resolve().parent.parent / "hooks" / "task_gate.py"


def ticket(n, status="In Progress", ac="- [ ] #1 Works", plan="1. Do it", risk="low", notes=""):
    return (f"---\nid: TASK-{n}\ntitle: Ticket {n}\nstatus: {status}\n---\n\n## Acceptance Criteria\n<!-- AC:BEGIN -->\n{ac}\n"
            f"<!-- AC:END -->\n\n## Implementation Plan\n<!-- SECTION:PLAN:BEGIN -->\n{plan}\n<!-- SECTION:PLAN:END -->\n\n" + (f"Risk: {risk}\n" if risk else "") + notes + "\n")


class GateTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = os.path.join(os.path.realpath(self.tmp.name), "repo")
        os.mkdir(self.root)
        self.git("init", "-q", "-b", "main")
        self.git("config", "user.email", "t@example.com")
        self.git("config", "user.name", "T")
        self.write("app.ts", "1")
        self.write("backlog/config.yml", 'statuses: ["To Do", "In Progress", "Done"]\n')
        self.git("add", "-A")
        self.git("commit", "-qm", "start")
        self.git("update-ref", "refs/remotes/origin/main", "HEAD")

    def git(self, *a, cwd=None):
        return subprocess.run(["git", *a], cwd=cwd or self.root, check=True, capture_output=True, text=True).stdout.strip()

    def write(self, path, text):
        p = Path(self.root, path)
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(text)

    def put(self, n, **k):
        self.write(f"backlog/tasks/task-{n} - T.md", ticket(n, **k))

    def run_gate(self, tool, given, cwd=None, extra=(), session="s"):
        r = subprocess.run([sys.executable, str(GATE), "pretool", *extra], capture_output=True, text=True, input=json.dumps(
            {"tool_name": tool, "tool_input": given, "cwd": cwd or self.root, "session_id": session}))
        self.assertEqual(r.returncode, 0, r.stderr)
        return json.loads(r.stdout)["hookSpecificOutput"]["permissionDecisionReason"] if r.stdout else ""

    def sh(self, command, **k):
        return self.run_gate("Bash", {"command": command}, **k)

    def edit(self, path="app.ts", **k):
        return self.run_gate("Edit", {"file_path": os.path.join(self.root, path)}, **k)

    def test_main_is_refused_but_reading_and_tickets_are_not(self):
        self.assertIn("on main", self.edit())
        self.assertIn("on main", self.sh("git add -A && git commit -m x"))
        self.assertIn("on main", self.sh("git push"))
        self.assertEqual("", self.edit("backlog/tasks/task-9 - N.md"))
        self.assertEqual("", self.sh("git status && git log && git fetch"))

    def test_branch_without_ticket(self):
        self.git("switch", "-qc", "quick-fix")
        for out in (self.edit(), self.sh("git commit -m x"), self.sh("git push -u origin quick-fix"), self.sh("gh pr create --fill")):
            self.assertIn("has no ticket", out)
            self.assertIn("backlog task create", out)

    def test_ticket_must_exist_and_be_ready(self):
        self.git("switch", "-qc", "task-5-x")
        self.assertIn("not on the board", self.edit())
        self.put(5, status="To Do")
        self.assertIn("Start it", self.edit())
        self.put(5, ac="")
        self.assertIn("no acceptance criteria", self.edit())
        self.put(5, plan="")
        self.assertIn("no plan", self.edit())
        self.put(5, risk="")
        self.assertIn("its risk", self.edit())
        self.put(5)
        self.assertEqual("", self.edit())
        self.assertEqual("", self.sh("git commit -m x && git push && gh pr create --fill"))
        self.put(55)
        self.git("switch", "-qc", "task-55-x")
        self.assertEqual("", self.edit())

    def test_old_branch_name_linked_in_ticket(self):
        self.git("switch", "-qc", "landing-enrich")
        self.put(14, notes="Branch: landing-enrich")
        self.assertEqual("", self.edit())
        self.git("switch", "-qc", "landing")
        self.assertIn("has no ticket", self.edit())

    def test_ways_to_write_the_command(self):
        self.git("switch", "-qc", "quick-fix")
        for c in (f"cd {self.root} && git commit -m x", f"git -C {self.root} commit -m x", f"D={self.root}; cd $D && git commit -m x",
                  f"bash -c 'cd {self.root}; git push'", f"cd {self.root}\nFOO=1 git commit -m 'a; b'", f"(cd {self.root}; git push)",
                  f"git -C {self.root} -c user.name=x cherry-pick abc", f"cd {self.root} && git commit -m \"$(cat <<'E'\nIt's\nE\n)\""):
            self.assertIn("has no ticket", self.sh(c, cwd="/"), c)
        for c in ("echo 'git commit'", "git log --grep push", "git push origin --delete old", "git push origin v1:refs/tags/v1",
                  "cat <<'E'\ngit push\nE"):
            self.assertEqual("", self.sh(c), c)

    def test_push_judges_the_branch_pushed(self):
        self.put(5)
        self.git("switch", "-qc", "task-5-x")
        self.assertIn("on main", self.sh("git push origin HEAD:main"))
        self.assertIn("on main", self.sh("git push origin task-5-x:refs/heads/main"))
        self.assertEqual("", self.sh("git push origin HEAD"))

    def test_merge_needs_evidence(self):
        self.git("switch", "-qc", "task-5-x")
        sha = self.git("rev-parse", "HEAD")
        done = dict(ac="- [x] #1 Works", risk="high: touches payments")
        self.put(5)
        self.assertIn("unticked", self.sh("gh pr merge"))
        self.put(5, **done)
        self.assertIn("test run", self.sh("gh pr merge"))
        self.put(5, notes=f"Tests: all pass at {sha[:9]}", **done)
        self.assertIn("separate review", self.sh("gh pr merge"))
        self.put(5, notes=f"Tests: all pass at {sha[:9]}\nReview: code-reviewer, no blockers", **done)
        self.assertEqual("", self.sh("gh pr merge"))
        self.git("add", "-A")
        self.git("commit", "-qm", "ticket only")
        self.assertEqual("", self.sh("gh pr merge"))
        self.write("app.ts", "2")
        self.git("commit", "-qam", "code")
        self.assertIn("Code changed after", self.sh("gh pr merge"))

    def test_a_batch_is_merged_only_when_every_ticket_is_ready(self):
        self.write("backlog/config.yml", 'statuses: ["To Do", "In Progress", "Testing", "Blocked", "CI/CD", "Done"]\n')
        self.git("switch", "-qc", "batch-5-6")
        self.write("app.ts", "2")
        self.git("add", "-A")
        self.git("commit", "-qm", "x", "--no-verify")
        ready = dict(status="CI/CD", ac="- [x] #1 Works", notes=f"Branch: task-5-x\nBranch: batch-5-6\nTests: all pass at {self.git('rev-parse', 'HEAD')}")
        self.put(5, **ready)
        self.put(6, **{**ready, "ac": "- [ ] #1 Works"})
        self.assertIn("TASK-6 has 1 unticked", self.sh("gh pr merge --squash"))
        self.put(6, **{**ready, "status": "Testing"})
        self.assertIn('TASK-6 is "Testing"', self.sh("gh pr merge --squash"))
        self.put(6, **ready)
        self.assertEqual("", self.sh("gh pr merge --squash"))
        self.put(6, status="Done", notes="Branch: batch-5-6")  # an older ticket of the same branch, already closed
        self.assertEqual("", self.sh("gh pr merge --squash"))
        self.put(5, status="Done", notes="Branch: batch-5-6")
        self.assertIn('is "Done"', self.sh("gh pr merge --squash"))

    def test_no_ticket_of_a_batch_is_left_out(self):
        self.git("switch", "-qc", "task-5-x")
        done = dict(ac="- [x] #1 Works")
        tests = f"Tests: all pass at {self.git('rev-parse', 'HEAD')}"
        self.put(6, notes=f"Branch: task-5-x\n{tests}", **done)
        self.put(5)  # named by the branch, not ready
        self.assertIn("TASK-5 has 1 unticked", self.sh("gh pr merge"))
        self.put(5, status="To Do")  # the number in the name was a mistake: that ticket never started
        self.assertEqual("", self.sh("gh pr merge"))
        self.put(5, notes=tests, **done)
        self.assertEqual("", self.sh("gh pr merge"))
        for note in ("Unblocked. Branch: task-5-x (same PR)", "Branch: task-5-x, with TASK-5"):
            self.put(7, notes=note)
            self.assertIn("TASK-7 mentions", self.sh("gh pr merge"), note)
            self.assertEqual("", self.edit(), note)
        self.put(7, notes="Unblocked. Branch: task-5-xy (another branch)")
        self.assertEqual("", self.sh("gh pr merge"))
        self.put(7, status="Done", notes="Branch: task-5-x (old)")
        self.assertEqual("", self.sh("gh pr merge"))

    def dated(self, n, day, created="2026-01-01", name="T", **k):
        self.write(f"backlog/tasks/task-{n} - {name}.md",
                   ticket(n, **k).replace("\n---", f"\ncreated_date: '{created}'\nupdated_date: '{day}'\n---", 1))

    def on_main(self):
        self.git("add", "-A")
        self.git("commit", "-qm", "x")
        self.git("update-ref", "refs/remotes/origin/main", "HEAD")

    def test_rewording_or_unlinking_a_ticket_settles_the_merge(self):
        for note, refusal in (("Branch: task-5-x (theirs)", "TASK-7 mentions"), ("Branch: task-5-x", "TASK-7 has 1 unticked")):
            self.git("switch", "-q", "main")
            self.dated(7, "2026-01-02", notes=note)
            self.on_main()
            self.git("switch", "-qC", "task-5-x")
            self.put(5, ac="- [x] #1 Works", notes=f"Branch: task-5-x\nTests: all pass at {self.git('rev-parse', 'HEAD')}")
            self.assertIn(refusal, self.sh("gh pr merge"))
            self.dated(7, "2026-01-03", notes="Not part of this")
            self.assertEqual("", self.sh("gh pr merge"), note)
            self.git("add", "-A")
            self.git("commit", "-qm", "y")

    def test_a_newer_unlinked_copy_on_main_counts(self):
        self.dated(7, "2026-01-03", notes="Not part of this")
        self.on_main()
        self.git("switch", "-qc", "task-5-x")
        self.put(5, ac="- [x] #1 Works", notes=f"Branch: task-5-x\nTests: all pass at {self.git('rev-parse', 'HEAD')}")
        self.dated(7, "2026-01-02", notes="Branch: task-5-x")
        self.assertEqual("", self.sh("gh pr merge"))

    def test_a_ticket_reworded_on_the_pushed_branch_counts(self):
        self.dated(7, "2026-01-02", notes="Branch: task-5-x (theirs)")
        self.on_main()
        self.git("switch", "-qc", "task-5-x")
        self.dated(7, "2026-01-03", notes="Not part of this")
        self.put(5, ac="- [x] #1 Works", notes=f"Branch: task-5-x\nTests: all pass at {self.git('rev-parse', 'HEAD')}")
        self.git("add", "-A")
        self.git("commit", "-qm", "y")
        self.git("update-ref", "refs/remotes/origin/task-5-x", "HEAD")
        os.remove(os.path.join(self.root, "backlog/tasks/task-7 - T.md"))
        self.assertEqual("", self.sh("gh pr merge"))

    def test_someone_elses_ticket_with_the_same_number_hides_nothing(self):
        self.git("switch", "-qc", "work")
        self.dated(7, "2026-01-02", notes="Branch: work")
        self.git("add", "-A")
        self.git("commit", "-qm", "x")
        self.git("update-ref", "refs/remotes/origin/work", "HEAD")
        self.dated(7, "2026-03-03", created="2026-03-03")  # another ticket, not linked
        self.assertEqual("", self.edit())

    def test_ways_to_write_the_link(self):
        self.git("switch", "-qc", "task-5-x")
        self.put(5, ac="- [x] #1 Works", notes=f"Branch: task-5-x\nTests: all pass at {self.git('rev-parse', 'HEAD')}")
        for note in ("**Branch:** task-5-x", "Branch: **task-5-x**", "- Branch: `task-5-x`"):
            self.put(7, notes=note)
            self.assertIn("TASK-7 has 1 unticked", self.sh("gh pr merge"), note)
        for note in ("Branch: task-4-y, task-5-x", "Branch: origin/task-5-x", "Branches: task-5-x", "Branches: `task-4-y` and `task-5-x`", "Branch task-5-x",
                     "Branch: a; task-5-x", "Branch: a or task-5-x", "Branch: a / task-5-x"):
            self.put(7, notes=note)
            self.assertIn("TASK-7 mentions", self.sh("gh pr merge"), note)
        for note in ("Branch: task-7-z, started from task-5-x", "Builds on the branch task-5-x", "Branch: task-5-x-more", "Branch: my/task-5-x"):
            self.put(7, notes=note)
            self.assertEqual("", self.sh("gh pr merge"), note)

    def test_a_mention_does_not_hide_another_tickets_clean_link(self):
        self.git("switch", "-qc", "batch")
        self.dated(7, "2026-01-02", notes="Branch: batch (a)")
        self.dated(7, "2026-02-02", created="2026-02-02", name="U", notes="Branch: batch")
        self.assertEqual("", self.edit())

    def test_two_tickets_that_only_mention_the_branch_do_not_stop_an_edit(self):
        self.git("switch", "-qc", "task-5-x")
        self.put(5)
        self.dated(7, "2026-01-02", notes="Branch: task-5-x (a)")
        self.dated(7, "2026-02-02", created="2026-02-02", name="U", notes="Branch: task-5-x (b)")
        self.assertEqual("", self.edit())

    def test_what_each_status_allows(self):
        self.write("backlog/config.yml", 'statuses: ["To Do", "In Progress", "Testing", "Blocked", "CI/CD", "Done"]\n')
        self.git("switch", "-qc", "task-5-x")
        ready = dict(ac="- [x] #1 Works", notes=f"Tests: pass at {self.git('rev-parse', 'HEAD')}\nBlocked on: the owner: the price")
        self.write("app.ts", "2")
        for status, allowed in {"To Do": "", "In Progress": "ecpo", "Testing": "ecpo", "Blocked": "", "CI/CD": "pom", "Done": ""}.items():
            self.put(5, status=status, **ready)
            for key, out in {"e": self.edit(), "c": self.sh("git commit -am x"), "p": self.sh("git push"),
                             "o": self.sh("gh pr create"), "m": self.sh("gh pr merge")}.items():
                self.assertEqual(key in allowed, out == "", f"{status} {key}: {out}")
        self.put(5, status="Blocked", **ready)
        self.assertIn("blocked on the owner: the price", self.edit())

    def test_ticket_files_can_be_committed_in_any_status(self):
        self.git("switch", "-qc", "task-5-x")
        self.put(5, status="Done")
        self.assertEqual("", self.sh("git add -A && git commit -m x"))
        self.write("app.ts", "2")
        self.assertIn("Reopen", self.sh("git add -A && git commit -m x"))

    def test_worktree_on_an_old_branch_uses_the_main_board(self):
        self.git("rm", "-rq", "--cached", "backlog")
        self.git("commit", "-qm", "no board in git")
        tree = self.root + "-wt"
        self.git("worktree", "add", "-q", "-b", "old", tree)
        self.assertIn("has no ticket", self.run_gate("Write", {"file_path": tree + "/a.ts"}, cwd=tree))
        self.put(7, notes="Branch: old")
        self.assertEqual("", self.run_gate("Write", {"file_path": tree + "/a.ts"}, cwd=tree))

    def test_folders_that_are_not_projects_and_projects_without_a_board(self):
        other = tempfile.TemporaryDirectory()
        self.addCleanup(other.cleanup)
        self.assertEqual("", self.run_gate("Write", {"file_path": other.name + "/a"}, cwd=other.name, extra=["--global"]))
        self.git("init", "-q", cwd=other.name)
        self.assertEqual("", self.run_gate("Write", {"file_path": other.name + "/a"}, cwd=other.name, extra=["--global"]))
        self.git("remote", "add", "origin", "git@example.com:a/b.git", cwd=other.name)
        k = dict(cwd=other.name, extra=["--global"], session=str(uuid.uuid4()))
        self.assertIn("/bootstrap-project", self.run_gate("Write", {"file_path": other.name + "/a"}, **k))
        self.assertEqual("", self.run_gate("Write", {"file_path": other.name + "/a"}, **k))

    def test_valid_work_is_not_refused(self):
        self.put(5)
        self.git("switch", "-qc", "task-5-x")
        self.git("tag", "v1.0.0")
        for c in ("git push -u origin HEAD 2>&1 | tail -5", "git push origin HEAD > /tmp/x", 'git push -u origin "$(git branch --show-current)"',
                  "B=`git branch --show-current`; git push origin $B", "git push origin @{u}", "git push origin HEAD # don't",
                  "git push origin v1.0.0", f"export R={self.root}; cd $R && git commit -am x", "cd - && git commit -am x",
                  'git commit -am "$(cat <<\'E-F\'\nIt\'s (fine\nE-F\n)" && git push',
                  'cd "$(mktemp -d)" && git init -q && git commit -m x', "git clone u foo && cd foo && git commit -m x"):
            self.assertEqual("", self.sh(c), c)
        self.git("switch", "-q", "main")
        for c in ("git cherry-pick --abort", "git commit --help", "gh pr merge --help", "git switch -c task-5-y && git add -A && git commit -m x",
                  "# git push", "gh pr merge 5 -R other/repo", "gh pr merge https://github.com/other/repo/pull/5"):
            self.assertEqual("", self.sh(c), c)

    def test_second_review_cases(self):
        self.put(5)
        self.git("add", "-A")
        self.git("commit", "-qm", "b")
        self.git("update-ref", "refs/remotes/origin/main", "HEAD")
        for c in ("cat > n.md <<EOF\nIt's $(date); then git push\nEOF", "cat >> a.md <<EOF\nx\nEOF\ngit status; git log --grep push",
                  "echo $'it\\'s'; git log --grep=push", "git log ${x:-don't} --grep push"):
            self.assertEqual("", self.sh(c), c)
        self.assertIn("written out", self.sh('D=$(dirname x); cd "$D" && git commit -m x'))
        self.git("switch", "-qc", "task-5-x")
        for c in (f"cd {self.root} && git commit -a -F - <<EOF\nmsg\nEOF", "git tag v9 && git push origin v9"):
            self.assertEqual("", self.sh(c), c)
        self.git("switch", "-qc", "quick-fix")
        for c in ("sudo -n git push", "git commit -F - <<EOF\nx\nEOF", "git checkout task-5-x a.ts && git commit -m x"):
            self.assertIn("has no ticket", self.sh(c), c)

    def test_ticket_only_pushes_in_any_status(self):
        self.git("switch", "-qc", "task-5-x")
        for status in ("Done", "To Do"):
            self.put(5, status=status)
            self.assertEqual("", self.sh("git add backlog && git commit -m x && git push"), status)
            self.git("add", "-A")
            self.git("commit", "-qm", "ticket")
            self.assertEqual("", self.sh("git push && gh pr create --fill"), status)
        self.write("app.ts", "2")
        self.git("commit", "-qam", "code")
        self.put(5, status="Done", notes="more")
        self.assertIn("Reopen", self.sh("git push"))
        self.assertIn("Reopen", self.sh("git add backlog && git commit -m x && git push"))
        self.git("update-ref", "refs/remotes/origin/task-5-x", "HEAD")
        self.git("commit", "-qam", "close the ticket")
        self.assertEqual("", self.sh("git push"))
        self.assertIn("Reopen", self.sh("gh pr create --fill"))

    def test_ticket_exception_does_not_let_code_through(self):
        self.git("remote", "add", "origin", "git@example.com:a/b.git")
        self.git("switch", "-qc", "code")
        self.write("app.ts", "2")
        self.git("commit", "-qam", "code")
        self.git("switch", "-q", "main")
        self.git("switch", "-qc", "quick")
        self.put(9, status="To Do")
        self.assertIn("one at a time", self.sh("git switch -c q2 code && git add backlog && git commit -m x && git push -u origin q2"))
        for c in ("git merge code", "git mv app.ts b.ts", "git cherry-pick code", "git checkout code -- app.ts"):
            self.assertIn("has no ticket", self.sh(f"git add backlog && {c} && git commit -m x && git push"), c)
            self.assertIn("has no ticket", self.sh(f"git add backlog && git commit -m x && {c} && git push"), c)
        self.assertIn("has no ticket", self.sh("echo 3 > app.ts; git add -A && git commit -m x && git push"))
        self.assertEqual("", self.sh("git add -A && git commit -m x && git push"))
        self.git("add", "-A")
        self.git("commit", "-qm", "ticket")
        self.assertEqual("", self.sh("git push"))
        self.assertIn("has no ticket", self.sh("git push origin code:quick"))
        api = dict(owner="a", repo="b", branch="quick")
        for tool, k in (("create_or_update_file", {"path": "app.ts"}), ("push_files", {"files": [{"path": "backlog/a.md"}, {"path": "app.ts"}]})):
            self.assertIn("has no ticket", self.run_gate("mcp__github__" + tool, {**api, **k}), tool)
        self.assertEqual("", self.run_gate("mcp__github__push_files", {**api, "files": [{"path": "backlog/a.md"}]}))
        self.git("mv", "app.ts", "backlog/app.ts")
        self.assertIn("has no ticket", self.sh("git commit -m x"))
        self.git("commit", "-qm", "moved")
        self.assertIn("has no ticket", self.sh("git push"))

    def test_closing_a_ticket_in_one_command_or_after_merging_main(self):
        self.write("backlog/tasks/task-9 - N.md", ticket(9, status="To Do"))
        self.assertEqual("", self.sh("git switch -c task-9-n && git add backlog && git commit -m x && git push -u origin HEAD && gh pr create --fill"))
        self.git("switch", "-qc", "task-5-x")
        self.put(5)
        self.write("app.ts", "2")
        self.git("add", "-A")
        self.git("commit", "-qm", "work")
        self.git("update-ref", "refs/remotes/origin/task-5-x", "HEAD")
        self.write("other.ts", "1")
        self.git("add", "-A")
        self.git("commit", "-qm", "main moved on")
        self.git("update-ref", "refs/remotes/origin/main", "HEAD")
        self.put(5, status="Done")
        self.git("commit", "-qam", "close")
        self.assertEqual("", self.sh("git push"))

    def test_two_tickets_with_one_number_in_one_folder(self):
        self.git("switch", "-qc", "task-5-x")
        for name, day in (("A", "2026-01-01"), ("B", "2026-02-02")):
            self.write(f"backlog/tasks/task-5 - {name}.md", ticket(5).replace("\n---", f"\ncreated_date: '{day}'\n---", 1))
        self.assertIn("two different tickets", self.edit())

    def test_same_number_used_twice(self):
        def put(status, day):
            self.write("backlog/tasks/task-5 - T.md", ticket(5, status=status).replace("\n---", f"\ncreated_date: '{day}'\nupdated_date: '{day}'\n---", 1))
        put("Done", "2026-02-02")
        self.git("add", "-A")
        self.git("commit", "-qm", "someone else's")
        self.git("update-ref", "refs/remotes/origin/main", "HEAD")
        self.git("switch", "-qc", "task-5-x")
        put("In Progress", "2026-01-01")
        self.assertEqual("", self.edit())

    def test_conflicts_can_be_settled_in_ci(self):
        self.write("backlog/config.yml", 'statuses: ["To Do", "In Progress", "CI/CD", "Done"]\n')
        self.put(5, status="CI/CD")
        self.git("switch", "-qc", "task-5-x")
        self.assertIn("no longer changes", self.edit())
        self.write(".git/MERGE_HEAD", self.git("rev-parse", "HEAD") + "\n")
        self.assertEqual("", self.edit())
        os.remove(os.path.join(self.root, ".git/MERGE_HEAD"))
        self.write(".git/REBASE_HEAD", self.git("rev-parse", "HEAD") + "\n")  # git leaves this behind after a rebase
        self.assertIn("no longer changes", self.edit())

    def test_less_common_ways_past(self):
        self.git("switch", "-qc", "quick-fix")
        for c in ("timeout 60 git push", "while ! git push; do sleep 1; done", "env -u X git commit -m x", "sudo -u a git commit -m x",
                  "bash -lc 'git push'", "eval 'git push'", "bash <<'E'\ngit push\nE", 'echo "$(git push)"', "x=`git push`",
                  "# don't\ngit commit -m x\n# can't", "(cd / && ls); git commit -m x", "gh pr new --fill", "\\git push",
                  "echo 2 > new.ts && git add -A && git commit -m x", "echo 2 > new.ts; git add new.ts; git commit -m x",
                  "cat <<EOF\nEOF\ngit commit -m x\necho EOF"):
            self.assertIn("has no ticket", self.sh(c), c)
        self.assertIn("on main", self.sh("git push origin main --tags"))
        self.assertIn("on main", self.sh("git checkout main && git commit -m x"))
        self.assertIn("has no ticket", self.run_gate("mcp__ccd_pr__set_auto_merge", {"enabled": True, "url": ""}))

    def test_a_new_repo_can_push_main_once(self):
        self.git("update-ref", "-d", "refs/remotes/origin/main")
        self.assertEqual("", self.sh("git push -u origin main"))

    def test_link_wins_over_number_and_subtasks_work(self):
        self.git("switch", "-qc", "claude/task-99-foo")
        self.put(7, notes="Branch: claude/task-99-foo")
        self.assertEqual("", self.edit())
        self.git("switch", "-qc", "task-5.1-x")
        self.put(5)
        self.assertIn("TASK-5.1, which is not", self.edit())
        self.put("5.1")
        self.assertEqual("", self.edit())

    def test_newest_copy_of_a_ticket_counts(self):
        self.git("switch", "-qc", "task-5-x")
        old, new = "\nupdated_date: '2026-01-01T00:00:00Z'\n---", "\nupdated_date: '2026-01-02T00:00:00Z'\n---"
        def put(status, date):
            self.write("backlog/tasks/task-5 - T.md", ticket(5, status=status).replace("\n---", date, 1))
        put("In Progress", old)
        self.git("add", "-A")
        self.git("commit", "-qm", "x")
        self.git("update-ref", "refs/remotes/origin/task-5-x", "HEAD")
        put("Done", new)
        self.assertIn("Reopen", self.edit())
        put("To Do", old.replace("2026", "2025"))
        self.assertEqual("", self.edit())

    def test_evidence_formats(self):
        self.git("switch", "-qc", "task-5-x")
        sha = self.git("rev-parse", "HEAD")[:9]
        done = dict(ac="- [x] #1 Works", risk="")
        for tests, review, ok in ((f"12 pass, 0 failed at `{sha}`", "sub-agent, ok", True), (f"pass at commit {sha}", "x, ok", True),
                                  (f"new test fails without the fix, passes with it, failover ok at {sha}", "None blocking; two nits", True),
                                  (f"test failing before the fix now passes, all 4 error states checked at {sha}", "changes requested in round 1 are fixed", True),
                                  (f"2 errors at {sha}", "ok", False), (f"pass at {sha}", "n/a", False), (f"pass at {sha}", "changes requested", False),
                                  (f"3 FAILED at {sha}", "x, ok", False), (f"pass at {sha}", "pending", False), ("pass at 0000000", "x", False)):
            self.put(5, notes=f"**Risk:** high\n- **Tests:** {tests}\nReview: {review}", **done)
            self.assertEqual(ok, "" == self.sh("gh pr merge"), tests + review)

    def test_whole_lines_before_an_unreadable_one_are_judged(self):
        """The shell runs the lines before an unclosed quote, so those are read as usual."""
        self.put(5)
        self.git("switch", "-qc", "task-5-x")
        other = os.path.join(self.tmp.name, "other")
        subprocess.run(["git", "init", "-q", other], check=True)
        for c in ("git push origin main", 'git push origin HEAD:"main"', "git push origin \\\nmain", "sudo git push origin main",
                  "if true; then git push origin main; fi", "bash -c 'git push origin main'", "B=main; git push origin $B",
                  "git switch main\ngit push"):
            self.assertIn("on main", self.sh(c + '\necho "oops'), c)
        for c in ("git push origin task-5-x # not main", "git push origin main:task-5-x", 'git stash push -m "wip on main"',
                  f"git -C {other} push origin main", f"cd {other}\ngit push origin main"):
            self.assertEqual("", self.sh(c + '\necho "oops'), c)

    def test_unknown_mode_is_an_error(self):
        for args in (["claude"], ["git"], ["git", "pre-psh"], []):
            r = subprocess.run([sys.executable, str(GATE), *args], input="{}", capture_output=True, text=True, cwd=self.root)
            self.assertEqual(2, r.returncode, args)
            self.assertIn("unknown mode", r.stderr)

    def test_broken_files_and_input(self):
        self.put(5)
        self.git("switch", "-qc", "task-5-x")
        Path(self.root, "backlog/tasks/task-6 - bad.md").write_bytes(b"\xff\xfe")
        self.git("add", "-A")
        self.git("commit", "-qm", "x")
        self.git("update-ref", "refs/remotes/origin/main", "HEAD")
        self.assertEqual("", self.edit())
        r = subprocess.run([sys.executable, str(GATE), "pretool"], input="", capture_output=True, text=True)
        self.assertEqual((0, ""), (r.returncode, r.stdout))

    def test_empty_board_only_reminds_in_the_global_hook(self):
        self.git("remote", "add", "origin", "git@example.com:a/b.git")
        k = dict(extra=["--global"], session=str(uuid.uuid4()))
        self.assertIn("/bootstrap-project", self.edit(**k))
        self.assertEqual("", self.edit(**k))

    def test_git_hooks(self):
        env = {**os.environ, "PATH": os.environ["PATH"]}
        hooks = Path(self.root, ".git/hooks")
        hooks.mkdir(exist_ok=True)
        (hooks / "pre-commit").write_text(f'#!/bin/sh\nexec "{sys.executable}" "{GATE}" git pre-commit\n')
        (hooks / "pre-commit").chmod(0o755)
        self.write("app.ts", "3")
        r = subprocess.run(["git", "commit", "-qam", "x"], cwd=self.root, capture_output=True, text=True, env=env)
        self.assertNotEqual(0, r.returncode)
        self.assertIn("[ticket gate]", r.stderr)
        self.put(5)
        self.git("switch", "-qc", "task-5-x")
        self.git("commit", "-qam", "x")


def flat(suite):
    """Every single test in the file, whichever class it is in."""
    for t in suite:
        yield from flat(t) if isinstance(t, unittest.TestSuite) else [t]


def run_side_by_side():
    """Every test has its own folder and mostly waits for git, so they run at the same time. True when all passed."""
    def one(test):
        r = unittest.TestResult()
        test.run(r)
        return test, r

    tests = list(flat(unittest.defaultTestLoader.loadTestsFromModule(sys.modules[__name__])))
    with ThreadPoolExecutor(max_workers=2 * (os.cpu_count() or 1)) as pool:
        results = list(pool.map(one, tests))
    bad = [(t, text) for t, r in results for _, text in r.failures + r.errors]
    for t, text in bad:
        print(f"FAIL: {t}\n{text}", file=sys.stderr)
    ran = sum(r.testsRun for _, r in results)
    print(f"Ran {ran} tests, {len(bad)} failed", file=sys.stderr)
    return ran > 0 and not bad


if __name__ == "__main__":
    if len(sys.argv) > 1:  # test names or unittest options
        unittest.main()
    sys.exit(0 if run_side_by_side() else 1)
