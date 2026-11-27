# Agent Skills

Skills for Claude Code and other agents that read the `SKILL.md` format.

| Skill | Description |
|---|---|
| [codex-delegate](skills/codex-delegate) | Hand implementation work to the OpenAI Codex CLI, run it in parallel git worktrees, and review what comes back. |
| [premium-web-design](skills/premium-web-design) | Build websites that look art-directed instead of AI-generated, and scan existing ones for the usual AI design tells. |

## Install

### Claude Code plugin marketplace

```
/plugin marketplace add ZexerCode/agent-skills
/plugin install codex-delegate@zexercode-skills
/plugin install premium-web-design@zexercode-skills
```

### Manual

Copy a skill folder into your skills directory.

macOS / Linux:

```
git clone https://github.com/ZexerCode/agent-skills
cp -r agent-skills/skills/premium-web-design ~/.claude/skills/
```

Windows (PowerShell):

```
git clone https://github.com/ZexerCode/agent-skills
Copy-Item -Recurse agent-skills\skills\premium-web-design $HOME\.claude\skills\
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

## premium-web-design

Most AI-built sites look alike because every choice is a default: Inter, a purple gradient, three feature cards, "Unlock the power of". The newer dark version is no better: an empty black hero, a colored glow in the corner, drifting dots and a glowing dot as the logo. This skill makes Claude pick a direction first (seven of them, from dark atmospheric pages to Swiss gallery layouts), put one real visual subject on the first screen, set real tokens for type, color and motion, build one signature moment, and write copy that sounds like a person.

It ships with `slop_check.py`, a scanner for HTML, CSS, JSX/TSX, Vue, Svelte and Astro that scores a project from 0 to 100 on patterns such as purple gradients, gradient text, tinted glows, particle dust, dot logos, pages with no visual subject, blurred blobs, emoji icons, template section stacks, invented social proof and stock phrases in English and Turkish, and lists missing craft details like reduced-motion support and focus styles.

Things to ask for:

- "Design a portfolio for me, dark and quiet, nothing that looks AI-made."
- "This landing page looks generic. Find out why and fix it."
- "Redo the hero in the luxury editorial direction."

The scanner also works on its own:

```
python3 skills/premium-web-design/scripts/slop_check.py ./src
python3 skills/premium-web-design/scripts/slop_check.py index.html --limit 10 --json
```

## Development

```
python -m unittest discover -s tests -v
```

The codex-delegate tests use a fake `codex` executable, so they need neither network access nor a Codex account.

## License

[MIT](LICENSE)
