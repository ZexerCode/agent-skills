# Writing a brief for Codex

Codex starts with no memory of your conversation. Everything it needs has to be in the brief.

## Template

```markdown
# <Task title>

## Goal
<What should be true when this is done, in one or two sentences.>

## Context
<Project, language, frameworks, and why this change is needed.>
<Files to read first, with a short note on each.>

## Scope
Change only: <files or directories>
Do not touch: <files, public APIs, configuration>

## Requirements
- <Concrete, checkable requirement>
- <Edge case that matters>

## Checks
Run these and make sure they pass:
- <command>

## Report
Do not commit. When you are done, reply with:
- what you changed and why, file by file
- the commands you ran and their results
- anything you could not finish or are unsure about
```

## Tips

- Name exact paths, functions and commands. "Fix the tests" is vague; "make `tests/test_parser.py::test_dates` pass without editing the test" is not.
- Put the acceptance check in the brief. Codex works best toward a command it can run.
- Point to an existing file as the style example instead of describing the style.
- One brief, one outcome. Two unrelated changes means two runs.
- Say what must stay the same: public interfaces, test files, dependencies.
- For a read-only question, ask for the answer format you want, such as a list of files with line numbers.
