from __future__ import annotations

import json
import os
import shutil
import stat
import subprocess
import sys
import tempfile
import time
import unittest
from pathlib import Path

TESTS = Path(__file__).resolve().parent
SCRIPT = TESTS.parent / "skills" / "codex-delegate" / "scripts" / "codex_delegate.py"
FAKE = TESTS / "fake_codex.py"
GIT_CONFIG = """[user]
\tname = Test
\temail = test@example.com
[init]
\tdefaultBranch = main
[commit]
\tgpgsign = false
"""


def remove_tree(path: Path) -> None:
    def retry(function, target, _info):
        os.chmod(target, stat.S_IWRITE)
        function(target)

    if sys.version_info >= (3, 12):
        shutil.rmtree(path, onexc=retry)
    else:
        shutil.rmtree(path, onerror=retry)


def make_fake_codex(directory: Path) -> Path:
    if os.name == "nt":
        path = directory / "codex.cmd"
        script = f'@echo off\r\n"{sys.executable}" "{FAKE}" %*\r\nexit /b %errorlevel%\r\n'
        path.write_bytes(script.encode("utf-8"))
    else:
        path = directory / "codex"
        path.write_bytes(f'#!/bin/sh\nexec "{sys.executable}" "{FAKE}" "$@"\n'.encode("utf-8"))
        path.chmod(0o755)
    return path


def process_alive(pid: int) -> bool:
    if os.name == "nt":
        result = subprocess.run(
            ["tasklist", "/FI", f"PID eq {pid}", "/NH"],
            stdout=subprocess.PIPE,
            stderr=subprocess.DEVNULL,
            text=True,
            errors="replace",
        )
        return str(pid) in result.stdout
    try:
        os.kill(pid, 0)
    except ProcessLookupError:
        return False
    except PermissionError:
        return True
    return True


class DelegateTestCase(unittest.TestCase):
    def setUp(self):
        self.temp = Path(tempfile.mkdtemp(prefix="codex-delegate-test-")).resolve()
        self.repo = self.temp / "repo"
        self.repo.mkdir()
        bin_dir = self.temp / "bin"
        bin_dir.mkdir()
        git_config = self.temp / "gitconfig"
        git_config.write_text(GIT_CONFIG, encoding="utf-8")
        self.log = self.temp / "codex-calls.jsonl"
        self.env = dict(os.environ)
        for key in ("FAKE_CODEX_MODE", "FAKE_CODEX_WRITE", "FAKE_CODEX_MESSAGE", "FAKE_CODEX_PID_FILE"):
            self.env.pop(key, None)
        self.env.update({
            "CODEX_DELEGATE_CODEX": str(make_fake_codex(bin_dir)),
            "CODEX_DELEGATE_WORKTREES": str(self.temp / "worktrees"),
            "FAKE_CODEX_LOG": str(self.log),
            "GIT_CONFIG_GLOBAL": str(git_config),
            "GIT_CONFIG_NOSYSTEM": "1",
            "GIT_CEILING_DIRECTORIES": str(self.temp),
        })
        self.git("init", "-q")
        (self.repo / "app.py").write_text("print('hello')\n", encoding="utf-8")
        self.git("add", "app.py")
        self.git("commit", "-q", "-m", "initial")

    def tearDown(self):
        remove_tree(self.temp)

    def git(self, *args, cwd=None):
        result = subprocess.run(
            ["git", *args],
            cwd=str(cwd or self.repo),
            env=self.env,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True,
            encoding="utf-8",
            errors="replace",
        )
        if result.returncode != 0:
            self.fail(f"git {' '.join(args)} failed: {result.stderr}")
        return result.stdout.strip()

    def delegate(self, *args, cwd=None, stdin=None, expect=0, **variables):
        environment = dict(self.env)
        environment.update(variables)
        result = subprocess.run(
            [sys.executable, str(SCRIPT), *args],
            cwd=str(cwd or self.repo),
            env=environment,
            input=stdin if stdin is not None else "",
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True,
            encoding="utf-8",
            errors="replace",
        )
        if expect is not None:
            self.assertEqual(result.returncode, expect, msg=result.stdout + result.stderr)
        return result

    def calls(self):
        if not self.log.exists():
            return []
        lines = self.log.read_text(encoding="utf-8").splitlines()
        return [json.loads(line) for line in lines if line.strip()]

    def runs_dir(self) -> Path:
        common = Path(self.git("rev-parse", "--git-common-dir"))
        if not common.is_absolute():
            common = self.repo / common
        return common.resolve() / "codex-delegate" / "runs"

    def record(self, name):
        return json.loads((self.runs_dir() / name / "run.json").read_text(encoding="utf-8"))

    def write_record(self, name, **changes):
        path = self.runs_dir() / name / "run.json"
        record = json.loads(path.read_text(encoding="utf-8"))
        record.update(changes)
        path.write_text(json.dumps(record), encoding="utf-8")


class RunTests(DelegateTestCase):
    def test_run_in_place_records_session_report_and_changes(self):
        result = self.delegate("run", "first-task", "--task", "Create notes.txt", FAKE_CODEX_WRITE="notes.txt")
        self.assertIn("first-task: completed", result.stdout)
        self.assertIn("?? notes.txt", result.stdout)
        self.assertIn("Done. Created the file.", result.stdout)
        self.assertIn("1,200 in (800 cached), 40 out", result.stdout)
        self.assertTrue((self.repo / "notes.txt").exists())

        record = self.record("first-task")
        self.assertEqual(record["status"], "completed")
        self.assertEqual(record["session_id"], "thread-0001")
        self.assertEqual(record["rounds"][0]["exit_code"], 0)

        call = self.calls()[0]
        argv = call["argv"]
        self.assertEqual(argv[:2], ["exec", "--json"])
        self.assertEqual(argv[argv.index("-s") + 1], "workspace-write")
        self.assertEqual(Path(argv[argv.index("-C") + 1]).resolve(), self.repo)
        self.assertEqual(argv[-1], "-")
        self.assertNotIn("--skip-git-repo-check", argv)
        self.assertEqual(call["prompt"].strip(), "Create notes.txt")
        self.assertEqual(self.git("status", "--porcelain"), "?? notes.txt")

    def test_in_place_run_marks_files_changed_before_it(self):
        (self.repo / "app.py").write_text("print('edited')\n", encoding="utf-8")
        result = self.delegate("run", "marks", "--task", "Add a file", FAKE_CODEX_WRITE="new.txt")
        self.assertIn(" M app.py  (changed before this run)", result.stdout)
        self.assertIn("?? new.txt\n", result.stdout)

    def test_task_file_and_stdin_keep_unicode(self):
        brief = self.temp / "brief.md"
        brief.write_text("# Görev\n\nTürkçe karakterler: ğüşıöç İ\n", encoding="utf-8")
        self.delegate("run", "from-file", "--task-file", str(brief))
        self.delegate("run", "from-stdin", "--task-file", "-", stdin="Stdin üzerinden görev\n")
        first, second = self.calls()
        self.assertEqual(first["prompt"].strip(), "# Görev\n\nTürkçe karakterler: ğüşıöç İ")
        self.assertEqual(second["prompt"].strip(), "Stdin üzerinden görev")

    def test_options_are_forwarded_to_codex(self):
        self.delegate(
            "run", "opts", "--task", "t", "--model", "gpt-test", "--effort", "high",
            "--network", "--config", "foo.bar=1", "--sandbox", "read-only",
        )
        argv = self.calls()[0]["argv"]
        self.assertEqual(argv[argv.index("-m") + 1], "gpt-test")
        self.assertEqual(argv[argv.index("-s") + 1], "read-only")
        self.assertIn('model_reasoning_effort="high"', argv)
        self.assertIn("sandbox_workspace_write.network_access=true", argv)
        self.assertIn("foo.bar=1", argv)

    def test_invalid_input_is_rejected_before_codex_starts(self):
        self.assertIn("invalid --effort", self.delegate("run", "a", "--task", "t", "--effort", "HIGH", expect=2).stderr)
        self.assertIn("KEY=VALUE", self.delegate("run", "b", "--task", "t", "--config", "novalue", expect=2).stderr)
        self.assertIn("--timeout", self.delegate("run", "c", "--task", "t", "--timeout", "-1", expect=2).stderr)
        self.assertIn("task is empty", self.delegate("run", "d", "--task", "   ", expect=2).stderr)
        self.assertIn("run names", self.delegate("run", "../escape", "--task", "t", expect=2).stderr)
        self.assertIn("run names", self.delegate("run", "name.lock", "--task", "t", expect=2).stderr)
        self.assertIn("not found", self.delegate("run", "e", "--task-file", "missing.md", expect=2).stderr)
        self.assertEqual(self.calls(), [])
        self.assertIn("no runs", self.delegate("list").stdout)

    def test_run_names_must_be_unique(self):
        self.delegate("run", "dup", "--task", "t")
        result = self.delegate("run", "dup", "--task", "t", expect=2)
        self.assertIn("already exists", result.stderr)
        self.assertEqual(len(self.calls()), 1)

    def test_missing_codex_binary_is_reported(self):
        result = self.delegate(
            "run", "nocodex", "--task", "t", expect=2,
            CODEX_DELEGATE_CODEX=str(self.temp / "missing-codex"),
        )
        self.assertIn("missing file", result.stderr)
        self.assertIn("no runs", self.delegate("list").stdout)

    def test_failed_run_reports_codex_errors(self):
        result = self.delegate("run", "broken", "--task", "t", expect=1, FAKE_CODEX_MODE="fail")
        self.assertIn("broken: failed", result.stdout)
        self.assertIn("errors:\n  model is not available\n", result.stdout)
        self.assertIn("(Codex did not send a final message)", result.stdout)
        self.assertEqual(self.record("broken")["status"], "failed")

    def test_failed_run_without_events_shows_stderr(self):
        result = self.delegate("run", "crashed", "--task", "t", expect=1, FAKE_CODEX_MODE="crash")
        self.assertIn("crashed: failed", result.stdout)
        self.assertIn("errors:\n  error: unexpected argument '--bogus' found\n  Usage: codex exec [OPTIONS]\n", result.stdout)
        self.assertEqual(self.record("crashed")["rounds"][0]["exit_code"], 2)

    def test_zero_token_usage_is_not_shown(self):
        result = self.delegate("run", "free", "--task", "t", FAKE_CODEX_MODE="zero-usage")
        self.assertNotIn("tokens:", result.stdout)

    def test_missing_report_falls_back_to_last_message(self):
        result = self.delegate(
            "run", "quiet", "--task", "t",
            FAKE_CODEX_MODE="no-report", FAKE_CODEX_MESSAGE="Final answer from events",
        )
        self.assertIn("Final answer from events", result.stdout)
        report = self.runs_dir() / "quiet" / "report-1.md"
        self.assertEqual(report.read_text(encoding="utf-8").strip(), "Final answer from events")

    def test_timeout_stops_codex_and_its_children(self):
        pid_file = self.temp / "codex.pid"
        started = time.monotonic()
        result = self.delegate(
            "run", "slow", "--task", "t", "--timeout", "3", expect=1,
            FAKE_CODEX_MODE="hang", FAKE_CODEX_PID_FILE=str(pid_file),
        )
        self.assertLess(time.monotonic() - started, 60)
        self.assertIn("slow: timeout", result.stdout)
        self.assertIn("stopped at the time limit", result.stdout)
        self.assertEqual(self.record("slow")["status"], "timeout")
        pid = int(pid_file.read_text(encoding="utf-8"))
        deadline = time.monotonic() + 10
        while process_alive(pid) and time.monotonic() < deadline:
            time.sleep(0.2)
        self.assertFalse(process_alive(pid))

    def test_outside_git_uses_skip_flag_and_local_state(self):
        plain = self.temp / "plain"
        plain.mkdir()
        result = self.delegate("run", "loose", "--task", "t", cwd=plain)
        self.assertIn("--skip-git-repo-check", self.calls()[0]["argv"])
        self.assertIn("not a git repository", result.stdout)
        self.assertTrue((plain / ".codex-delegate" / "runs" / "loose" / "run.json").is_file())
        self.assertIn("needs a git repository", self.delegate("run", "wt", "--worktree", "--task", "t", cwd=plain, expect=2).stderr)
        self.assertIn("needs a git repository", self.delegate("review", "rv", "--uncommitted", cwd=plain, expect=2).stderr)


class WorktreeTests(DelegateTestCase):
    def test_worktree_run_keeps_changes_on_its_own_branch(self):
        result = self.delegate("run", "isolated", "--worktree", "--task", "Add a file", FAKE_CODEX_WRITE="feature.txt")
        record = self.record("isolated")
        worktree = Path(record["workdir"])
        self.assertEqual(worktree.parent, (self.temp / "worktrees").resolve())
        self.assertTrue((worktree / "feature.txt").exists())
        self.assertFalse((self.repo / "feature.txt").exists())
        self.assertEqual(record["branch"], "codex/isolated")
        self.assertEqual(self.git("rev-parse", "--abbrev-ref", "HEAD", cwd=worktree), "codex/isolated")
        self.assertEqual(Path(self.calls()[0]["cwd"]).resolve(), worktree.resolve())
        self.assertEqual(self.git("status", "--porcelain"), "")
        self.assertIn("branch:    codex/isolated", result.stdout)
        self.assertIn("?? feature.txt", result.stdout)
        self.assertEqual(result.stderr, "")

    def test_worktree_warns_about_uncommitted_changes(self):
        (self.repo / "app.py").write_text("print('edited')\n", encoding="utf-8")
        result = self.delegate("run", "warned", "--worktree", "--task", "t")
        self.assertIn("uncommitted changes", result.stderr)

    def test_worktree_from_subdirectory_starts_in_matching_folder(self):
        package = self.repo / "pkg"
        package.mkdir()
        (package / "module.py").write_text("value = 1\n", encoding="utf-8")
        self.git("add", "pkg")
        self.git("commit", "-q", "-m", "add package")
        self.delegate("run", "nested", "--worktree", "--task", "t", cwd=package)
        record = self.record("nested")
        self.assertEqual(Path(record["workdir"]).name, "pkg")
        self.assertEqual(Path(self.calls()[0]["cwd"]).resolve(), Path(record["workdir"]).resolve())

    def test_worktree_needs_a_commit_and_a_free_branch(self):
        self.git("branch", "codex/taken")
        self.assertIn("already exists", self.delegate("run", "taken", "--worktree", "--task", "t", expect=2).stderr)
        self.assertIn("unknown base", self.delegate("run", "nobase", "--worktree", "--base", "nope", "--task", "t", expect=2).stderr)
        empty = self.temp / "empty"
        empty.mkdir()
        self.git("init", "-q", cwd=empty)
        result = self.delegate("run", "fresh", "--worktree", "--task", "t", cwd=empty, expect=2)
        self.assertIn("no commits yet", result.stderr)
        self.assertEqual(self.calls(), [])

    def test_commits_on_the_branch_are_listed(self):
        self.delegate("run", "committed", "--worktree", "--task", "t", FAKE_CODEX_WRITE="f.txt")
        worktree = Path(self.record("committed")["workdir"])
        self.git("add", "-A", cwd=worktree)
        self.git("commit", "-q", "-m", "Add f.txt", cwd=worktree)
        shown = self.delegate("show", "committed").stdout
        self.assertIn("changes:   none", shown)
        self.assertIn("commits:   1", shown)
        self.assertIn("Add f.txt", shown)


class ResumeAndReviewTests(DelegateTestCase):
    def test_resume_continues_the_recorded_session(self):
        self.delegate("run", "follow", "--sandbox", "read-only", "--task", "Look around")
        result = self.delegate("resume", "follow", "--task", "Now fix it", "--sandbox", "workspace-write")
        call = self.calls()[1]
        argv = call["argv"]
        self.assertEqual(argv[:4], ["exec", "resume", "thread-0001", "--json"])
        self.assertIn('sandbox_mode="workspace-write"', argv)
        self.assertEqual(argv[-1], "-")
        self.assertEqual(Path(call["cwd"]).resolve(), self.repo)
        self.assertEqual(call["prompt"].strip(), "Now fix it")
        record = self.record("follow")
        self.assertEqual(len(record["rounds"]), 2)
        self.assertEqual(record["sandbox"], "workspace-write")
        self.assertIn("round:     2 of 2", result.stdout)

    def test_resume_keeps_the_original_sandbox_and_network(self):
        self.delegate("run", "keep", "--sandbox", "read-only", "--network", "--task", "t")
        self.delegate("resume", "keep", "--task", "again")
        argv = self.calls()[1]["argv"]
        self.assertIn('sandbox_mode="read-only"', argv)
        self.assertIn("sandbox_workspace_write.network_access=true", argv)

    def test_resume_runs_inside_the_worktree(self):
        self.delegate("run", "wt-follow", "--worktree", "--task", "t")
        self.delegate("resume", "wt-follow", "--task", "more")
        workdir = Path(self.record("wt-follow")["workdir"]).resolve()
        self.assertEqual(Path(self.calls()[1]["cwd"]).resolve(), workdir)

    def test_resume_refuses_a_running_run_unless_forced(self):
        self.delegate("run", "busy", "--task", "t")
        self.write_record("busy", status="running")
        self.assertIn("still marked as running", self.delegate("resume", "busy", "--task", "x", expect=2).stderr)
        self.delegate("resume", "busy", "--task", "x", "--force")
        self.assertIn("no run named", self.delegate("resume", "ghost", "--task", "x", expect=2).stderr)

    def test_resume_needs_a_session_id(self):
        self.delegate("run", "nosession", "--task", "t")
        self.write_record("nosession", session_id=None)
        self.assertIn("no recorded Codex session", self.delegate("resume", "nosession", "--task", "x", expect=2).stderr)

    def test_review_with_target_and_instructions_sends_one_prompt(self):
        result = self.delegate("review", "second-look", "--uncommitted", "--task", "Focus on errors")
        call = self.calls()[0]
        argv = call["argv"]
        self.assertEqual(argv[:4], ["exec", "review", "--json", "-o"])
        self.assertNotIn("--uncommitted", argv)
        self.assertEqual(argv[-1], "-")
        self.assertTrue(call["prompt"].startswith("Review the uncommitted changes"))
        self.assertTrue(call["prompt"].strip().endswith("Focus on errors"))
        record = self.record("second-look")
        self.assertEqual(record["kind"], "review")
        self.assertEqual(record["sandbox"], "read-only")
        self.assertIn("review:    --uncommitted", result.stdout)
        self.assertNotIn("changes:", result.stdout)

    def test_review_scopes_are_described_in_the_prompt(self):
        self.delegate("review", "against-main", "--base", "main", "--task", "Check naming")
        self.delegate("review", "one-commit", "--commit", "abc123", "--task", "Check naming")
        first, second = (call["prompt"] for call in self.calls())
        self.assertIn("merge base with main", first)
        self.assertIn("commit abc123", second)

    def test_review_without_instructions_uses_codex_presets(self):
        self.delegate("review", "plain", "--base", "main")
        argv = self.calls()[0]["argv"]
        self.assertEqual(argv[-2:], ["--base", "main"])
        self.assertNotIn("-", argv)
        self.assertEqual(self.calls()[0]["prompt"], "")
        self.delegate("review", "by-commit", "--commit", "HEAD")
        self.assertEqual(self.calls()[1]["argv"][-2:], ["--commit", "HEAD"])
        self.delegate("review", "local", "--uncommitted")
        self.assertEqual(self.calls()[2]["argv"][-1], "--uncommitted")

    def test_review_with_only_instructions(self):
        result = self.delegate("review", "custom", "--task", "Look for race conditions in app.py")
        call = self.calls()[0]
        self.assertEqual(call["argv"][-1], "-")
        self.assertEqual(call["prompt"].strip(), "Look for race conditions in app.py")
        self.assertIn("review:    custom instructions", result.stdout)

    def test_review_needs_a_target_or_instructions(self):
        result = self.delegate("review", "missing-target", expect=2)
        self.assertIn("say what to review", result.stderr)
        self.assertEqual(self.calls(), [])
        self.assertIn("no runs", self.delegate("list").stdout)


class ListShowCleanTests(DelegateTestCase):
    def test_list_and_show(self):
        self.assertIn("no runs", self.delegate("list").stdout)
        self.delegate("run", "alpha", "--task", "t")
        self.delegate("run", "beta", "--worktree", "--task", "t")
        listing = self.delegate("list").stdout.splitlines()
        self.assertTrue(listing[0].startswith("NAME"))
        self.assertTrue(any(line.startswith("alpha") and "completed" in line for line in listing))
        self.assertTrue(any(line.startswith("beta") and "codex/beta" in line for line in listing))
        shown = self.delegate("show", "alpha").stdout
        self.assertIn("alpha: completed", shown)
        self.assertIn("Done. Created the file.", shown)
        self.assertIn("no run named", self.delegate("show", "missing", expect=2).stderr)

    def test_clean_removes_worktree_branch_and_run(self):
        self.delegate("run", "tidy", "--worktree", "--task", "t")
        worktree = Path(self.record("tidy")["workdir"])
        result = self.delegate("clean", "tidy")
        self.assertIn("deleted branch codex/tidy", result.stdout)
        self.assertIn("removed run tidy", result.stdout)
        self.assertFalse(worktree.exists())
        self.assertEqual(self.git("branch", "--list", "codex/tidy"), "")
        self.assertIn("no runs", self.delegate("list").stdout)

    def test_clean_protects_uncommitted_work_unless_forced(self):
        self.delegate("run", "keep", "--worktree", "--task", "t", FAKE_CODEX_WRITE="work.txt")
        worktree = Path(self.record("keep")["workdir"])
        result = self.delegate("clean", "keep", expect=1)
        self.assertIn("uncommitted changes", result.stderr)
        self.assertTrue((worktree / "work.txt").exists())
        self.delegate("clean", "keep", "--force")
        self.assertFalse(worktree.exists())
        self.assertEqual(self.git("branch", "--list", "codex/keep"), "")

    def test_clean_keeps_an_unmerged_branch(self):
        self.delegate("run", "feature", "--worktree", "--task", "t", FAKE_CODEX_WRITE="f.txt")
        worktree = Path(self.record("feature")["workdir"])
        self.git("add", "-A", cwd=worktree)
        self.git("commit", "-q", "-m", "feature", cwd=worktree)
        result = self.delegate("clean", "feature")
        self.assertIn("kept branch codex/feature", result.stdout)
        self.assertNotEqual(self.git("branch", "--list", "codex/feature"), "")
        self.assertFalse(worktree.exists())

    def test_clean_deletes_the_branch_after_a_merge(self):
        self.delegate("run", "merged", "--worktree", "--task", "t", FAKE_CODEX_WRITE="f.txt")
        worktree = Path(self.record("merged")["workdir"])
        self.git("add", "-A", cwd=worktree)
        self.git("commit", "-q", "-m", "feature", cwd=worktree)
        self.git("merge", "-q", "--no-ff", "-m", "merge feature", "codex/merged")
        result = self.delegate("clean", "merged")
        self.assertIn("deleted branch codex/merged", result.stdout)
        self.assertTrue((self.repo / "f.txt").exists())

    def test_clean_refuses_a_running_run_unless_forced(self):
        self.delegate("run", "busy", "--task", "t")
        self.write_record("busy", status="running")
        self.assertIn("still marked as running", self.delegate("clean", "busy", expect=1).stderr)
        self.delegate("clean", "busy", "--force")
        self.assertIn("no runs", self.delegate("list").stdout)

    def test_clean_all(self):
        self.delegate("run", "one", "--task", "t")
        self.delegate("run", "two", "--worktree", "--task", "t")
        self.delegate("clean", "--all")
        self.assertIn("no runs", self.delegate("list").stdout)
        self.assertIn("no runs", self.delegate("clean", "--all").stdout)
        self.assertIn("give a run name", self.delegate("clean", expect=2).stderr)


if __name__ == "__main__":
    unittest.main()
