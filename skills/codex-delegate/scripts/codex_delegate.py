from __future__ import annotations

import argparse
import hashlib
import json
import os
import re
import shutil
import signal
import stat
import subprocess
import sys
import tempfile
import time
from contextlib import ExitStack
from datetime import datetime
from pathlib import Path

IS_WINDOWS = os.name == "nt"
NAME_PATTERN = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._-]{0,63}$")
EFFORT_PATTERN = re.compile(r"^[a-z]+$")
SANDBOX_MODES = ("read-only", "workspace-write", "danger-full-access")
BRANCH_PREFIX = "codex/"
DEFAULT_TIMEOUT = 1800
ACTIVE_STATES = ("starting", "running")


class DelegateError(Exception):
    pass


def timestamp() -> str:
    return datetime.now().astimezone().isoformat(timespec="seconds")


def decode(data: bytes) -> str:
    return data.decode("utf-8", errors="replace")


def write_file(path: Path, text: str) -> None:
    path.write_bytes(text.encode("utf-8"))


def git(args: list[str], cwd: Path, check: bool = True) -> subprocess.CompletedProcess:
    try:
        result = subprocess.run(
            ["git", *args],
            cwd=str(cwd),
            stdin=subprocess.DEVNULL,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
        )
    except FileNotFoundError as exc:
        raise DelegateError("git was not found on PATH") from exc
    if check and result.returncode != 0:
        detail = decode(result.stderr).strip() or decode(result.stdout).strip()
        raise DelegateError(f"git {' '.join(args)} failed: {detail}")
    return result


def git_text(args: list[str], cwd: Path) -> str:
    return decode(git(args, cwd).stdout).strip()


def parse_porcelain(output: str) -> list[tuple[str, str]]:
    entries = []
    parts = output.split("\0")
    index = 0
    while index < len(parts):
        item = parts[index]
        index += 1
        if len(item) < 4:
            continue
        code, path = item[:2], item[3:]
        if code[0] in "RC":
            index += 1
        entries.append((code, path))
    return entries


def status_entries(cwd: Path) -> list[tuple[str, str]]:
    try:
        result = git(["status", "--porcelain=v1", "-z", "-uall"], cwd, check=False)
    except DelegateError:
        return []
    if result.returncode != 0:
        return []
    return parse_porcelain(decode(result.stdout))


def remove_tree(path: Path) -> None:
    def retry(function, target, _info):
        os.chmod(target, stat.S_IWRITE)
        function(target)

    if sys.version_info >= (3, 12):
        shutil.rmtree(path, onexc=retry)
    else:
        shutil.rmtree(path, onerror=retry)


class Project:
    def __init__(self, cwd: Path):
        if not cwd.is_dir():
            raise DelegateError(f"directory not found: {cwd}")
        self.cwd = cwd.resolve()
        self.is_git = False
        self.root = self.cwd
        self.toplevel = self.cwd
        state_root = self.cwd / ".codex-delegate"
        try:
            probe = git(["rev-parse", "--git-common-dir"], self.cwd, check=False)
        except DelegateError:
            probe = None
        if probe is not None and probe.returncode == 0:
            common_dir = Path(decode(probe.stdout).strip())
            if not common_dir.is_absolute():
                common_dir = self.cwd / common_dir
            self.is_git = True
            self.toplevel = Path(git_text(["rev-parse", "--show-toplevel"], self.cwd)).resolve()
            self.root = self._main_worktree() or self.toplevel
            state_root = common_dir.resolve() / "codex-delegate"
        self.runs_dir = state_root / "runs"

    def _main_worktree(self) -> Path | None:
        listing = git_text(["worktree", "list", "--porcelain"], self.cwd)
        for line in listing.splitlines():
            if line.startswith("worktree "):
                return Path(line[len("worktree "):]).resolve()
        return None

    def worktrees_dir(self) -> Path:
        override = os.environ.get("CODEX_DELEGATE_WORKTREES")
        if override:
            return Path(override).expanduser().resolve()
        digest = hashlib.sha1(str(self.root).lower().encode("utf-8")).hexdigest()[:8]
        slug = re.sub(r"[^A-Za-z0-9._-]+", "-", self.root.name).strip("-") or "repo"
        return Path(tempfile.gettempdir()).resolve() / "codex-delegate" / f"{slug}-{digest}"

    def run_names(self) -> list[str]:
        if not self.runs_dir.is_dir():
            return []
        return sorted(
            entry.name for entry in self.runs_dir.iterdir() if (entry / "run.json").is_file()
        )


def check_name(name: str) -> str:
    if not NAME_PATTERN.match(name) or ".." in name or name.endswith((".", ".lock")):
        raise DelegateError(
            "run names may contain letters, digits, '.', '_' and '-', "
            "must start with a letter or digit and be at most 64 characters"
        )
    return name


def resolve_cwd(value: str | None) -> Path:
    return Path(value).expanduser() if value else Path.cwd()


def load_record(project: Project, name: str) -> dict:
    path = project.runs_dir / name / "run.json"
    if not path.is_file():
        raise DelegateError(f"no run named '{name}' for {project.root}")
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except ValueError as exc:
        raise DelegateError(f"run file is damaged: {path}") from exc


def save_record(project: Project, record: dict) -> None:
    record["updated_at"] = timestamp()
    path = project.runs_dir / record["name"] / "run.json"
    temporary = path.with_name("run.json.tmp")
    write_file(temporary, json.dumps(record, indent=2, ensure_ascii=False) + "\n")
    os.replace(temporary, path)


def read_task(args: argparse.Namespace, required: bool = True) -> str | None:
    if args.task is not None:
        text = args.task
    elif args.task_file == "-":
        text = sys.stdin.buffer.read().decode("utf-8-sig", errors="replace")
    elif args.task_file is not None:
        path = Path(args.task_file).expanduser()
        if not path.is_file():
            raise DelegateError(f"task file not found: {path}")
        text = path.read_text(encoding="utf-8-sig")
    else:
        text = ""
    text = text.strip()
    if text:
        return text
    if required:
        raise DelegateError("the task is empty; pass --task TEXT or --task-file FILE")
    return None


def find_codex() -> str:
    override = os.environ.get("CODEX_DELEGATE_CODEX")
    if override:
        if not Path(override).is_file():
            raise DelegateError(f"CODEX_DELEGATE_CODEX points to a missing file: {override}")
        return override
    found = shutil.which("codex")
    if found and (not IS_WINDOWS or Path(found).suffix.lower() in (".exe", ".cmd", ".bat")):
        return found
    if IS_WINDOWS:
        for candidate in ("codex.exe", "codex.cmd", "codex.bat"):
            found = shutil.which(candidate)
            if found:
                return found
    raise DelegateError(
        "the codex CLI was not found on PATH; install it with "
        "`npm install -g @openai/codex` and sign in with `codex login`"
    )


def codex_options(args: argparse.Namespace, network: bool) -> list[str]:
    if args.timeout < 0:
        raise DelegateError("--timeout must be 0 or more seconds")
    options = []
    if args.model:
        options += ["-m", args.model]
    if args.effort:
        if not EFFORT_PATTERN.match(args.effort):
            raise DelegateError(f"invalid --effort value: {args.effort}")
        options += ["-c", f'model_reasoning_effort="{args.effort}"']
    if network:
        options += ["-c", "sandbox_workspace_write.network_access=true"]
    for item in args.config:
        if "=" not in item:
            raise DelegateError(f"--config expects KEY=VALUE, got '{item}'")
        options += ["-c", item]
    return options


def process_options() -> dict:
    if IS_WINDOWS:
        return {}
    return {"start_new_session": True}


def stop_process(process: subprocess.Popen) -> None:
    if process.poll() is not None:
        return
    if IS_WINDOWS:
        subprocess.run(
            ["taskkill", "/F", "/T", "/PID", str(process.pid)],
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
        )
        try:
            process.wait(timeout=10)
        except subprocess.TimeoutExpired:
            process.kill()
        return
    try:
        os.killpg(process.pid, signal.SIGTERM)
    except ProcessLookupError:
        return
    try:
        process.wait(timeout=10)
    except subprocess.TimeoutExpired:
        try:
            os.killpg(process.pid, signal.SIGKILL)
        except ProcessLookupError:
            pass


def parse_events(path: Path) -> dict:
    summary = {
        "thread_id": None,
        "usage": None,
        "errors": [],
        "failed": False,
        "last_message": "",
        "commands": 0,
    }
    if not path.is_file():
        return summary
    with open(path, "rb") as handle:
        for raw in handle:
            try:
                event = json.loads(decode(raw))
            except ValueError:
                continue
            if not isinstance(event, dict):
                continue
            kind = event.get("type")
            if kind == "thread.started" and event.get("thread_id"):
                summary["thread_id"] = event["thread_id"]
            elif kind == "turn.completed":
                summary["usage"] = event.get("usage")
            elif kind == "turn.failed":
                summary["failed"] = True
                error = event.get("error")
                message = error.get("message") if isinstance(error, dict) else error
                if message:
                    summary["errors"].append(str(message))
            elif kind == "error" and event.get("message"):
                summary["errors"].append(str(event["message"]))
            elif kind == "item.completed":
                item = event.get("item")
                if not isinstance(item, dict):
                    continue
                if item.get("type") == "agent_message" and item.get("text"):
                    summary["last_message"] = item["text"]
                elif item.get("type") == "command_execution":
                    summary["commands"] += 1
    summary["errors"] = list(dict.fromkeys(summary["errors"]))
    return summary


def read_report(path: Path) -> str:
    if not path.is_file():
        return ""
    return path.read_text(encoding="utf-8", errors="replace").strip()


def stderr_tail(path: Path, limit: int = 20) -> list[str]:
    if not path.is_file():
        return []
    lines = [line.rstrip() for line in decode(path.read_bytes()).splitlines() if line.strip()]
    return lines[-limit:]


def execute_round(project, record, kind, task, build, timeout) -> tuple[dict, str]:
    directory = project.runs_dir / record["name"]
    number = len(record["rounds"]) + 1
    paths = {
        "task": directory / f"task-{number}.md",
        "events": directory / f"events-{number}.jsonl",
        "report": directory / f"report-{number}.md",
        "stderr": directory / f"stderr-{number}.log",
    }
    if task is not None:
        write_file(paths["task"], task.replace("\r\n", "\n") + "\n")
    else:
        del paths["task"]
    command = build(paths["report"])
    entry = {
        "round": number,
        "kind": kind,
        "status": "running",
        "started_at": timestamp(),
        "files": {key: path.name for key, path in paths.items()},
    }
    record["rounds"].append(entry)
    record["status"] = "running"
    save_record(project, record)

    started = time.monotonic()
    timed_out = False
    interrupted = False
    with ExitStack() as stack:
        stdin = stack.enter_context(open(paths["task"], "rb")) if task is not None else subprocess.DEVNULL
        stdout = stack.enter_context(open(paths["events"], "wb"))
        stderr = stack.enter_context(open(paths["stderr"], "wb"))
        try:
            process = subprocess.Popen(
                command,
                cwd=record["workdir"],
                stdin=stdin,
                stdout=stdout,
                stderr=stderr,
                **process_options(),
            )
        except OSError as exc:
            entry.update(status="failed", finished_at=timestamp(), errors=[f"could not start codex: {exc}"])
            record["status"] = "failed"
            save_record(project, record)
            raise DelegateError(f"could not start codex: {exc}") from exc
        try:
            exit_code = process.wait(timeout=timeout or None)
        except subprocess.TimeoutExpired:
            timed_out = True
            stop_process(process)
            exit_code = process.wait()
        except KeyboardInterrupt:
            interrupted = True
            stop_process(process)
            exit_code = process.wait()

    events = parse_events(paths["events"])
    report = read_report(paths["report"])
    if not report and events["last_message"]:
        report = events["last_message"].strip()
        write_file(paths["report"], report + "\n")

    if interrupted:
        status = "interrupted"
    elif timed_out:
        status = "timeout"
    elif exit_code != 0 or events["failed"]:
        status = "failed"
    else:
        status = "completed"
    if status == "failed" and not events["errors"]:
        events["errors"] = stderr_tail(paths["stderr"])

    entry.update(
        status=status,
        finished_at=timestamp(),
        duration_seconds=round(time.monotonic() - started),
        exit_code=exit_code,
        usage=events["usage"],
        commands=events["commands"],
        errors=events["errors"],
    )
    if events["thread_id"]:
        record["session_id"] = events["thread_id"]
    record["status"] = status
    save_record(project, record)
    if interrupted:
        raise KeyboardInterrupt
    return entry, report


def collect_changes(record: dict) -> dict | None:
    if not record.get("git"):
        return None
    workdir = Path(record["workdir"])
    if not workdir.is_dir():
        return None
    try:
        result = git(["status", "--porcelain=v1", "-z", "-uall"], workdir, check=False)
    except DelegateError:
        return None
    if result.returncode != 0:
        return None
    commits = []
    if record.get("worktree") and record.get("base"):
        log = git(["log", "--format=%h %s", f"{record['base']}..HEAD"], workdir, check=False)
        if log.returncode == 0:
            commits = [line for line in decode(log.stdout).splitlines() if line.strip()]
    return {"files": parse_porcelain(decode(result.stdout)), "commits": commits}


def format_duration(seconds: int) -> str:
    if seconds < 60:
        return f"{seconds}s"
    if seconds < 3600:
        return f"{seconds // 60}m {seconds % 60:02d}s"
    return f"{seconds // 3600}h {seconds % 3600 // 60:02d}m"


def format_usage(usage) -> str:
    if not isinstance(usage, dict):
        return ""
    sent = usage.get("input_tokens")
    received = usage.get("output_tokens")
    if not isinstance(sent, int) or not isinstance(received, int) or not (sent or received):
        return ""
    text = f"{sent:,} in"
    cached = usage.get("cached_input_tokens")
    if isinstance(cached, int) and cached:
        text += f" ({cached:,} cached)"
    return f"{text}, {received:,} out"


def print_round(project: Project, record: dict, entry: dict, report: str) -> None:
    status = entry.get("status", "unknown")
    head = f"{record['name']}: {status}"
    if entry.get("duration_seconds") is not None:
        head += f" in {format_duration(entry['duration_seconds'])}"
    if entry.get("exit_code") is not None:
        head += f" (exit code {entry['exit_code']})"
    print(head)

    rows = []
    if len(record["rounds"]) > 1:
        rows.append(("round", f"{entry['round']} of {len(record['rounds'])}"))
    rows.append(("session", record.get("session_id") or "not recorded"))
    rows.append(("workdir", record["workdir"]))
    if record.get("branch"):
        rows.append(("branch", f"{record['branch']} (from {record['base'][:10]})"))
    if record.get("kind") == "review":
        rows.append(("review", record.get("target", "")))
    usage = format_usage(entry.get("usage"))
    if usage:
        rows.append(("tokens", usage))
    rows.append(("run files", str(project.runs_dir / record["name"])))
    for label, value in rows:
        print(f"{label + ':':<11}{value}")

    if record.get("kind") != "review":
        changes = collect_changes(record)
        if changes is None:
            if not record.get("git"):
                print(f"{'changes:':<11}not tracked (not a git repository)")
        else:
            files = changes["files"]
            before = set(record.get("dirty_before") or [])
            count = f"{len(files)} file" + ("" if len(files) == 1 else "s")
            print(f"{'changes:':<11}{count if files else 'none'}")
            for code, path in files:
                note = "  (changed before this run)" if path in before else ""
                print(f"  {code} {path}{note}")
            if changes["commits"]:
                print(f"{'commits:':<11}{len(changes['commits'])}")
                for line in changes["commits"]:
                    print(f"  {line}")

    if status not in ACTIVE_STATES and status != "completed" and entry.get("errors"):
        print("errors:")
        for message in entry["errors"]:
            print(f"  {message}")
    if status == "timeout":
        print("note:      Codex was stopped at the time limit; partial changes stay in the workdir")

    print()
    print("report:")
    if report:
        print(report)
    elif status in ACTIVE_STATES:
        print("(Codex is still working)")
    else:
        print("(Codex did not send a final message)")


def resolve_base(project: Project, ref: str) -> str:
    result = git(["rev-parse", "--verify", "--quiet", f"{ref}^{{commit}}"], project.cwd, check=False)
    if result.returncode != 0:
        if ref == "HEAD":
            raise DelegateError("the repository has no commits yet; make a first commit before using --worktree")
        raise DelegateError(f"unknown base revision: {ref}")
    return decode(result.stdout).strip()


def branch_exists(project: Project, branch: str) -> bool:
    result = git(["rev-parse", "--verify", "--quiet", f"refs/heads/{branch}"], project.cwd, check=False)
    return result.returncode == 0


def create_worktree(project: Project, name: str, base_ref: str) -> dict:
    base = resolve_base(project, base_ref)
    branch = BRANCH_PREFIX + name
    if branch_exists(project, branch):
        raise DelegateError(f"branch {branch} already exists; pick another name or delete the branch")
    path = project.worktrees_dir() / name
    if path.exists():
        raise DelegateError(f"worktree folder already exists: {path}")
    prefix = git_text(["rev-parse", "--show-prefix"], project.cwd)
    path.parent.mkdir(parents=True, exist_ok=True)
    git(["worktree", "add", "-b", branch, str(path), base], project.cwd)
    workdir = path / prefix if prefix else path
    if not workdir.is_dir():
        print(f"warning: {prefix} does not exist at {base[:10]}; Codex starts at the worktree root", file=sys.stderr)
        workdir = path
    if status_entries(project.toplevel):
        print(
            f"warning: {project.toplevel} has uncommitted changes; "
            f"the worktree starts from {base[:10]} and does not include them",
            file=sys.stderr,
        )
    return {"worktree_path": str(path), "workdir": str(workdir), "branch": branch, "base": base}


def new_record(project: Project, name: str, kind: str) -> dict:
    return {
        "name": name,
        "kind": kind,
        "status": "starting",
        "created_at": timestamp(),
        "project": str(project.root),
        "git": project.is_git,
        "worktree": False,
        "worktree_path": None,
        "workdir": str(project.cwd),
        "branch": None,
        "base": None,
        "sandbox": "read-only",
        "network": False,
        "model": None,
        "session_id": None,
        "dirty_before": [],
        "rounds": [],
    }


def ensure_new_run(project: Project, name: str) -> Path:
    directory = project.runs_dir / name
    if directory.exists():
        raise DelegateError(
            f"a run named '{name}' already exists; continue it with resume or remove it with clean"
        )
    return directory


def finish(project: Project, record: dict, entry: dict, report: str) -> int:
    print_round(project, record, entry, report)
    return 0 if entry["status"] == "completed" else 1


def cmd_run(args: argparse.Namespace) -> int:
    project = Project(resolve_cwd(args.cwd))
    name = check_name(args.name)
    directory = ensure_new_run(project, name)
    task = read_task(args)
    if args.worktree and not project.is_git:
        raise DelegateError("--worktree needs a git repository")
    options = codex_options(args, args.network)
    codex = find_codex()

    record = new_record(project, name, "task")
    record.update(sandbox=args.sandbox, network=args.network, model=args.model)
    if args.worktree:
        record.update(worktree=True, **create_worktree(project, name, args.base))
    elif project.is_git:
        record["dirty_before"] = [path for _, path in status_entries(project.cwd)]
    directory.mkdir(parents=True)
    save_record(project, record)

    def build(report: Path) -> list[str]:
        command = [codex, "exec", "--json", "-o", str(report), "-C", record["workdir"], "-s", args.sandbox]
        command += options
        if not project.is_git:
            command.append("--skip-git-repo-check")
        command.append("-")
        return command

    entry, report = execute_round(project, record, "task", task, build, args.timeout)
    return finish(project, record, entry, report)


def cmd_resume(args: argparse.Namespace) -> int:
    project = Project(resolve_cwd(args.cwd))
    name = check_name(args.name)
    record = load_record(project, name)
    if record.get("status") in ACTIVE_STATES and not args.force:
        raise DelegateError(
            f"run '{name}' is still marked as running; wait for it to finish or pass --force"
        )
    if not record.get("session_id"):
        raise DelegateError(f"run '{name}' has no recorded Codex session, so it cannot be resumed")
    if not Path(record["workdir"]).is_dir():
        raise DelegateError(f"the working directory of run '{name}' no longer exists: {record['workdir']}")
    task = read_task(args)
    sandbox = args.sandbox or record.get("sandbox") or "workspace-write"
    network = args.network or bool(record.get("network"))
    options = codex_options(args, network)
    codex = find_codex()
    record.update(sandbox=sandbox, network=network)
    if args.model:
        record["model"] = args.model

    def build(report: Path) -> list[str]:
        command = [
            codex, "exec", "resume", record["session_id"],
            "--json", "-o", str(report), "-c", f'sandbox_mode="{sandbox}"',
        ]
        command += options
        if not record.get("git"):
            command.append("--skip-git-repo-check")
        command.append("-")
        return command

    entry, report = execute_round(project, record, "resume", task, build, args.timeout)
    return finish(project, record, entry, report)


def cmd_review(args: argparse.Namespace) -> int:
    project = Project(resolve_cwd(args.cwd))
    name = check_name(args.name)
    directory = ensure_new_run(project, name)
    if not project.is_git:
        raise DelegateError("review needs a git repository")
    instructions = read_task(args, required=False)
    options = codex_options(args, False)
    if args.uncommitted:
        target = ["--uncommitted"]
        scope = "Review the uncommitted changes in this repository: staged, unstaged and untracked files."
    elif args.base:
        target = ["--base", args.base]
        scope = f"Review the changes on the current branch compared with its merge base with {args.base}."
    elif args.commit:
        target = ["--commit", args.commit]
        scope = f"Review the changes introduced by commit {args.commit}."
    elif instructions is not None:
        target = []
        scope = ""
    else:
        raise DelegateError("say what to review: --uncommitted, --base BRANCH, --commit SHA or --task TEXT")
    prompt = None
    if instructions is not None:
        prompt = f"{scope}\n\n{instructions}" if scope else instructions
        arguments = ["-"]
    else:
        arguments = target
    codex = find_codex()

    record = new_record(project, name, "review")
    record.update(target=" ".join(target) or "custom instructions", model=args.model)
    directory.mkdir(parents=True)
    save_record(project, record)

    def build(report: Path) -> list[str]:
        return [codex, "exec", "review", "--json", "-o", str(report)] + options + arguments

    entry, report = execute_round(project, record, "review", prompt, build, args.timeout)
    return finish(project, record, entry, report)


def cmd_list(args: argparse.Namespace) -> int:
    project = Project(resolve_cwd(args.cwd))
    rows = []
    for name in project.run_names():
        try:
            record = load_record(project, name)
        except DelegateError:
            continue
        rows.append((
            name,
            str(record.get("status", "unknown")),
            str(len(record.get("rounds") or [])),
            str(record.get("kind", "task")),
            str(record.get("branch") or record.get("workdir", "")),
            str(record.get("updated_at", "")),
        ))
    if not rows:
        print(f"no runs for {project.root}")
        return 0
    header = ("NAME", "STATUS", "ROUNDS", "KIND", "LOCATION", "UPDATED")
    widths = [max(len(row[column]) for row in [header, *rows]) for column in range(len(header))]
    for row in [header, *rows]:
        print("  ".join(value.ljust(width) for value, width in zip(row, widths)).rstrip())
    return 0


def cmd_show(args: argparse.Namespace) -> int:
    project = Project(resolve_cwd(args.cwd))
    name = check_name(args.name)
    record = load_record(project, name)
    if not record.get("rounds"):
        print(f"{name}: {record.get('status', 'unknown')}")
        print(f"{'workdir:':<11}{record.get('workdir', '')}")
        return 0
    entry = record["rounds"][-1]
    report_name = entry.get("files", {}).get("report")
    report = read_report(project.runs_dir / name / report_name) if report_name else ""
    print_round(project, record, entry, report)
    return 0


def clean_run(project: Project, name: str, force: bool) -> None:
    record = load_record(project, name)
    if record.get("status") in ACTIVE_STATES and not force:
        raise DelegateError(f"run '{name}' is still marked as running; pass --force to remove it anyway")
    worktree = record.get("worktree_path")
    if record.get("worktree") and worktree:
        path = Path(worktree)
        if path.is_dir():
            if not force and status_entries(path):
                raise DelegateError(
                    f"the worktree of '{name}' has uncommitted changes ({path}); "
                    "commit or merge them first, or pass --force to discard them"
                )
            git(["worktree", "remove", "--force", str(path)], project.cwd, check=False)
            if path.exists():
                remove_tree(path)
        git(["worktree", "prune"], project.cwd, check=False)
        branch = record.get("branch")
        if branch and branch_exists(project, branch):
            result = git(["branch", "-D" if force else "-d", branch], project.cwd, check=False)
            if result.returncode == 0:
                print(f"deleted branch {branch}")
            else:
                print(f"kept branch {branch}: it is not merged (pass --force to delete it)")
    remove_tree(project.runs_dir / name)
    print(f"removed run {name}")


def cmd_clean(args: argparse.Namespace) -> int:
    project = Project(resolve_cwd(args.cwd))
    if args.all:
        names = project.run_names()
        if not names:
            print(f"no runs for {project.root}")
            return 0
    elif args.name:
        names = [check_name(args.name)]
    else:
        raise DelegateError("give a run name or --all")
    failed = False
    for name in names:
        try:
            clean_run(project, name, args.force)
        except DelegateError as exc:
            print(f"error: {exc}", file=sys.stderr)
            failed = True
    return 1 if failed else 0


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="codex_delegate",
        description="Run the OpenAI Codex CLI as a sub-agent and keep track of what it does.",
    )

    common = argparse.ArgumentParser(add_help=False)
    common.add_argument("--cwd", help="project directory (default: current directory)")

    codex = argparse.ArgumentParser(add_help=False)
    codex.add_argument("-m", "--model", help="Codex model to use")
    codex.add_argument("--effort", help="reasoning effort, for example low, medium or high")
    codex.add_argument(
        "-c", "--config", action="append", default=[], metavar="KEY=VALUE",
        help="extra Codex config override, can be repeated",
    )
    codex.add_argument(
        "--timeout", type=int, default=DEFAULT_TIMEOUT,
        help=f"seconds before Codex is stopped, 0 for no limit (default: {DEFAULT_TIMEOUT})",
    )

    task = argparse.ArgumentParser(add_help=False)
    source = task.add_mutually_exclusive_group()
    source.add_argument("--task", help="task text")
    source.add_argument("--task-file", help="file with the task brief, '-' for stdin")

    commands = parser.add_subparsers(dest="command", required=True, metavar="COMMAND")

    run = commands.add_parser("run", parents=[common, codex, task], help="start Codex on a task")
    run.add_argument("name", help="short name for this run")
    run.add_argument("--worktree", action="store_true", help="work in a new git worktree on branch codex/NAME")
    run.add_argument("--base", default="HEAD", help="start point for --worktree (default: HEAD)")
    run.add_argument("--sandbox", choices=SANDBOX_MODES, default="workspace-write")
    run.add_argument("--network", action="store_true", help="allow network access inside the sandbox")
    run.set_defaults(handler=cmd_run)

    resume = commands.add_parser("resume", parents=[common, codex, task], help="send a follow-up to a run")
    resume.add_argument("name")
    resume.add_argument("--sandbox", choices=SANDBOX_MODES, help="default: the sandbox of the run")
    resume.add_argument("--network", action="store_true", help="allow network access inside the sandbox")
    resume.add_argument("--force", action="store_true", help="resume even if the run is marked as running")
    resume.set_defaults(handler=cmd_resume)

    review = commands.add_parser("review", parents=[common, codex, task], help="ask Codex for a code review")
    review.add_argument("name")
    target = review.add_mutually_exclusive_group()
    target.add_argument("--uncommitted", action="store_true", help="review staged, unstaged and untracked changes")
    target.add_argument("--base", help="review changes against this branch")
    target.add_argument("--commit", help="review the changes of this commit")
    review.set_defaults(handler=cmd_review)

    listing = commands.add_parser("list", parents=[common], help="list runs")
    listing.set_defaults(handler=cmd_list)

    show = commands.add_parser("show", parents=[common], help="show the latest result of a run")
    show.add_argument("name")
    show.set_defaults(handler=cmd_show)

    clean = commands.add_parser("clean", parents=[common], help="remove runs and their worktrees")
    clean.add_argument("name", nargs="?")
    clean.add_argument("--all", action="store_true", help="remove every run")
    clean.add_argument("--force", action="store_true", help="discard uncommitted work and unmerged branches")
    clean.set_defaults(handler=cmd_clean)

    return parser


def main(argv: list[str] | None = None) -> int:
    for stream in (sys.stdout, sys.stderr):
        reconfigure = getattr(stream, "reconfigure", None)
        if reconfigure:
            reconfigure(encoding="utf-8", errors="replace")
    args = build_parser().parse_args(argv)
    try:
        return args.handler(args)
    except DelegateError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2
    except KeyboardInterrupt:
        print("interrupted", file=sys.stderr)
        return 130


if __name__ == "__main__":
    sys.exit(main())
