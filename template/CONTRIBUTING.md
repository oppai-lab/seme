# Development

Everything runs through [uv](https://docs.astral.sh/uv/): it creates `.venv`, installs the
Python version in `.python-version`, and resolves dependencies into `uv.lock`.

## Setup

```bash
git init -b main   # if the project is not yet a Git repository
make setup
```

`make setup` creates `uv.lock` if missing, synchronizes `.venv`, and installs the Git hooks.

With [direnv](https://direnv.net/) (optional), `direnv allow` once: entering the directory then
creates `.venv` if missing, puts it on `PATH`, and loads `.env`. `.env` is local and ignored by
Git; `.env.example` documents the variables without values.

## Quality gate

`make check` runs, in order: `uv lock --check`, `ruff format --check`, `ruff check`,
`ty check`, and pytest with 100% branch coverage. It is the single gate:

- **pre-commit** hook: Ruff lint and format on the staged files, plus hygiene checks
  (whitespace, line endings, BOM, TOML/YAML syntax, merge markers, large files, private keys,
  broken symlinks, shebangs, Windows-illegal names).
- **pre-push** hook: the full `make check`.

Hooks run with [prek](https://prek.j178.dev), configured in `prek.toml`. The hygiene checks
are built into prek (nothing to download or update) and independent checks run in parallel.
Ruff runs from `uv.lock`, so hooks and `make` always use the same version. `make format`
fixes the whole tree at once; `uv run prek run --all-files` runs the hooks on every file.

Every Makefile command runs `uv run --locked`: if `pyproject.toml` and `uv.lock` disagree,
the command fails instead of silently rewriting the lockfile.

## Dependencies

```bash
uv add httpx          # runtime dependency, in [project].dependencies
uv add --dev hypothesis   # development tool, in the dev group, never shipped
make upgrade          # upgrade everything in uv.lock
make audit            # report known vulnerabilities
```

Dependency bounds are lower bounds only: `uv.lock` (committed) is what makes installs
reproducible. On GitHub, Dependabot (`.github/dependabot.yml`) opens weekly upgrade PRs for
`uv.lock`.

## Tooling

All configuration lives in `pyproject.toml`.

- **Ruff** formats and lints: real errors, security, modern idioms, imports, performance,
  logging, pytest style. Tests may use `assert`.
- **ty** type-checks the project and treats every diagnostic as an error.
- **pytest** runs in strict mode (unknown markers or options, non-strict xfails and duplicate
  parametrize ids fail) and turns warnings into errors. `make test-fast` skips tests marked
  `slow`. Coverage is only collected by `make test-cov`, so one test file runs fast.
- The minimum Python version lives in `requires-python`, which uv, Ruff and ty all read, and
  in `.python-version`; `tests/test_project_config.py` keeps them in agreement.
- The package is built with `uv_build` (`make build`); bump the version with
  `uv version --bump patch|minor|major`.

## VS Code

Install the recommended extensions (Python, Python Debugger, Ruff, ty). The shared
`.vscode/` settings use `.venv`, format and organize imports on save with Ruff, use ty for
language services, and discover tests in the Testing panel. **Run Task** and **Run and Debug**
(F5) offer the current file, the whole suite, or the current test file. If VS Code had
already picked another interpreter, run **Python: Select Interpreter** and choose `.venv`.

## Updating from the template

This project was generated with [Copier](https://copier.readthedocs.io); `.copier-answers.yml`
records the template and the answers. To pull in later template improvements:

```bash
uvx copier update   # needs a clean Git tree; conflicts show up as inline markers
```

Never edit `.copier-answers.yml` by hand.
