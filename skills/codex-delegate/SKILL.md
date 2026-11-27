---
name: codex-delegate
description: Hand implementation work to the OpenAI Codex CLI as a sub-agent, then review and merge what it produces. Use when the user asks to delegate to Codex, run Codex workers in parallel, split a plan between you and Codex, or get a second opinion or code review from Codex. Needs the codex CLI installed and signed in.
---

# Codex Delegate

You stay the lead: you plan, write the briefs, review the results and decide what lands. Codex does the hands-on work through `codex exec`.

Every run goes through `scripts/codex_delegate.py` (Python 3.10+, standard library only). It starts Codex with the right flags, keeps the brief, the event stream and Codex's final report, and remembers the session so you can send follow-ups.

```
python3 <skill-dir>/scripts/codex_delegate.py <command> ...
```

Use `python` instead of `python3` on Windows.

## Check first

Run `codex --version` and `codex login status`. If Codex is missing or signed out, tell the user how to fix it (`npm install -g @openai/codex`, then `codex login`) and stop.

## Workflow

1. **Plan.** Split the work into tasks that each own their files. Keep for yourself: design decisions, changes that cut across the codebase, anything that depends on this conversation. Delegate: well-defined tasks with a clear finish line, such as a module, a test suite, a migration or a bug with a reproduction.
2. **Brief.** Codex sees none of this conversation. Write each brief to a file following [references/brief.md](references/brief.md): goal, context, files it may touch, constraints, checks, what to report.
3. **Run.** One run per task, with a short kebab-case name.
4. **Review.** Read the report, then the actual diff, then run the checks yourself. The report is a claim, not proof.
5. **Follow up.** Send corrections with `resume`, or fix small things yourself.
6. **Land and clean up.** Merge what passed review, then `clean`.

## Commands

| Command | What it does |
|---|---|
| `run NAME --task-file FILE [--worktree]` | Start Codex on a task. `--worktree` gives it its own git worktree on branch `codex/NAME`. |
| `resume NAME --task "..."` | Continue the same Codex session with a follow-up. |
| `review NAME --uncommitted` | Read-only code review by Codex. Also `--base BRANCH`, `--commit SHA`, or just `--task` with your own instructions. |
| `list` | All runs of this repository and their status. |
| `show NAME` | Status, changed files and the latest report of a run. |
| `clean NAME` or `clean --all` | Remove a run, its worktree and its branch once merged. |

Options for `run`, `resume` and `review`:

- `--task TEXT` or `--task-file FILE` (`-` reads stdin)
- `--model MODEL`, `--effort low|medium|high`
- `--timeout SECONDS` (default 1800, `0` for no limit)
- `--config KEY=VALUE`, passed to Codex as `-c`, can be repeated
- `--cwd DIR` to work on another directory

`run` also takes `--sandbox read-only|workspace-write` (default `workspace-write`), `--network` and `--base REF` as the worktree start point. `resume` keeps the sandbox of the run unless you pass `--sandbox`.

Each command prints a plain-text summary: status, session id, working directory, branch, token usage, changed files, commits and Codex's report.

## Running it from Claude Code

- Codex runs take minutes. Start them with the Bash tool and `run_in_background: true`, then wait for the completion notification instead of polling.
- Quick jobs, like a short question or a review of a small diff, can run in the foreground with `--timeout 540`.
- For parallel work, start one background run per task, each with `--worktree`. Two runs must never change the same files.
- A worktree starts from the last commit. Uncommitted changes are not in it, so commit first (ask the user) when Codex needs them.

## Reviewing a run

1. `show NAME` for the report and the list of changed files.
2. Read the diff with `git -C <workdir> diff`, and read every new file marked `??`.
3. Run the checks from the brief inside the workdir.
4. Make sure Codex stayed within its files and did not weaken tests to get them passing.

## Landing a worktree run

Ask the user before committing or merging into their branch, unless they already asked for it.

```
git -C <workdir> add -A
git -C <workdir> commit -m "<message>"
git merge --no-ff codex/NAME
python3 <skill-dir>/scripts/codex_delegate.py clean NAME
```

`git merge --squash codex/NAME` followed by a commit works too; the branch then counts as unmerged, so remove it with `clean NAME --force`.

`clean` will not discard uncommitted work in a worktree or delete an unmerged branch. `--force` overrides both.

## Second opinion

`review` uses Codex's built-in reviewer and never edits files:

```
python3 <skill-dir>/scripts/codex_delegate.py review auth-check --uncommitted
python3 <skill-dir>/scripts/codex_delegate.py review auth-check --base main --task "Focus on error handling"
```

Without `--task` Codex runs its standard review of that scope. With `--task`, the scope and your instructions are sent together as one prompt.

To review a delegated run, point `--cwd` at its workdir. Check the findings against the code yourself before passing them on.

## Sandbox

- `workspace-write` (default): Codex can edit files inside the working directory. The network stays off unless you pass `--network`, for example to install packages.
- `read-only`: for questions, investigations and plans.
- `danger-full-access`: only when the user explicitly asks for it.

## When a run goes wrong

- `failed`: read the `errors` lines. Usual causes are a signed-out CLI, a model the account cannot use, or the sandbox blocking a command.
- `timeout`: Codex was stopped and partial changes stay in the workdir. Review them, then `resume` with a narrower request or `clean` the run.
- A run left as `running` after a crash can still be resumed or removed with `--force`.
