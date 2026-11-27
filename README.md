# Agent Skills

Skills for Claude Code and other agents that read the `SKILL.md` format.

| Skill | Description |
|---|---|
| [codex-delegate](skills/codex-delegate) | Hand implementation work to the OpenAI Codex CLI, run it in parallel git worktrees, and review what comes back. |

## Install

### Claude Code plugin marketplace

```
/plugin marketplace add ZexerCode/agent-skills
/plugin install codex-delegate@zexercode-skills
```

### Manual

Copy the skill folder into your skills directory.

macOS / Linux:

```
git clone https://github.com/ZexerCode/agent-skills
cp -r agent-skills/skills/codex-delegate ~/.claude/skills/
```

Windows (PowerShell):

```
git clone https://github.com/ZexerCode/agent-skills
Copy-Item -Recurse agent-skills\skills\codex-delegate $HOME\.claude\skills\
```

## codex-delegate

Claude plans the work and writes a brief for each task. Codex carries it out with `codex exec`, either in place or in its own git worktree. Claude then reads the diff, runs the checks and merges what passes.

Requirements: the [Codex CLI](https://github.com/openai/codex), signed in; git; Python 3.10 or newer.

Things to ask for:

- "Split this feature into three tasks and give them to Codex in parallel."
- "Have Codex write tests for `src/parser.py`, then check its work."
- "Ask Codex to review my uncommitted changes."

The helper script also works on its own:

```
python3 skills/codex-delegate/scripts/codex_delegate.py run add-tests --worktree --task-file brief.md
python3 skills/codex-delegate/scripts/codex_delegate.py show add-tests
python3 skills/codex-delegate/scripts/codex_delegate.py review add-tests-review --uncommitted --cwd <worktree>
python3 skills/codex-delegate/scripts/codex_delegate.py clean add-tests
```

Run data is kept inside the repository's `.git` folder, and worktrees are created in the system temp folder, so nothing shows up in `git status`. Set `CODEX_DELEGATE_WORKTREES` to put worktrees somewhere else.

## Development

```
python -m unittest discover -s tests -v
```

The tests use a fake `codex` executable, so they need neither network access nor a Codex account.

## License

[MIT](LICENSE)
