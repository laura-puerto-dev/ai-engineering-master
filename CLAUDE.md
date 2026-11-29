# AI Engineering Master — shared conventions

Exercises repo for the master's program: each numbered folder is an independent project with its own pyproject.toml and uv.lock. Launch Claude Code from the folder of the project you are working on.

## Working with me
- Communicate with me in Spanish. Code, comments, docs and commit messages stay in English.
- The project's own CLAUDE.md takes precedence over this file for that project.
- Only modify the project you are working on. Other projects may be read for reference, never changed.
- No commits, pushes or destructive operations (deleting files, resetting history, overwriting data) unless I ask for them explicitly.
- Never read or print secrets (`.env`, API keys, credentials) or private data folders.

## Conventions
- Python 3.12 + uv. Quality: `uv run ruff check`, `uv run mypy` (strict), `uv run pytest`.
- Tests that need real services carry the `integration` marker and are excluded by default. New projects configure this in `pyproject.toml` (`addopts = "-m 'not integration'"`), so `uv run pytest` is the standard command; in older projects without it, pass `-m "not integration"`. Run integration tests only when I ask.
- Real calls to LLMs or paid APIs go in manual smoke-test scripts, never in the automated suite, and run only with my approval.
- Heavy dependencies as optional extras; note in a comment which real version they were verified against, and when.
- No frameworks or abstractions that are not needed; every protocol exists to swap providers or use fakes in tests.
- Data and companies are always fictional. Never commit `.env` or personal data.
- Commit messages: `<project>: <Verb> <what>`. User-facing product text may be in another language when the product needs it.
- Each project README: status, architecture, decisions, how to run it, evaluation and pending work.
- When a project is finished, update the projects table in the root README.
