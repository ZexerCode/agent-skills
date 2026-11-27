import json
import os
import sys
import time
from pathlib import Path


def emit(event):
    sys.stdout.write(json.dumps(event) + "\n")
    sys.stdout.flush()


def option(argv, flag):
    if flag in argv:
        return argv[argv.index(flag) + 1]
    return None


def main():
    argv = sys.argv[1:]
    prompt = sys.stdin.buffer.read().decode("utf-8") if "-" in argv else ""
    log = os.environ.get("FAKE_CODEX_LOG")
    if log:
        with open(log, "a", encoding="utf-8") as handle:
            handle.write(json.dumps({"argv": argv, "cwd": os.getcwd(), "prompt": prompt}) + "\n")

    mode = os.environ.get("FAKE_CODEX_MODE", "ok")
    if mode == "crash":
        sys.stderr.write("error: unexpected argument '--bogus' found\n\nUsage: codex exec [OPTIONS]\n")
        return 2
    report = option(argv, "-o")
    thread_id = option(argv, "resume") or "thread-0001"
    emit({"type": "thread.started", "thread_id": thread_id})
    emit({"type": "turn.started"})

    if mode == "hang":
        pid_file = os.environ.get("FAKE_CODEX_PID_FILE")
        if pid_file:
            Path(pid_file).write_text(str(os.getpid()), encoding="utf-8")
        time.sleep(120)
        return 0

    if mode == "fail":
        emit({"type": "error", "message": "model is not available"})
        emit({"type": "turn.failed", "error": {"message": "model is not available"}})
        if report:
            Path(report).write_text("", encoding="utf-8")
        return 1

    target = os.environ.get("FAKE_CODEX_WRITE")
    if target:
        Path(target).write_text("written by codex\n", encoding="utf-8")
    emit({"type": "item.completed", "item": {"id": "item_0", "type": "command_execution", "exit_code": 0}})
    message = os.environ.get("FAKE_CODEX_MESSAGE", "Done. Created the file.")
    emit({"type": "item.completed", "item": {"id": "item_1", "type": "agent_message", "text": message}})
    if mode == "zero-usage":
        usage = {"input_tokens": 0, "cached_input_tokens": 0, "output_tokens": 0}
    else:
        usage = {"input_tokens": 1200, "cached_input_tokens": 800, "output_tokens": 40}
    emit({"type": "turn.completed", "usage": usage})
    if report and mode != "no-report":
        Path(report).write_text(message, encoding="utf-8")
    return 0


if __name__ == "__main__":
    sys.exit(main())
