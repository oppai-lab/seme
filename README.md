# SEME

**SEME is an Essential Modern Environment**: a small [Copier](https://copier.readthedocs.io)
template for Python projects, built on three principles: reliability, simplicity, and current
standards.

## Create a project

Requires [uv](https://docs.astral.sh/uv/getting-started/installation/), `git` and `make`.

```bash
uvx copier copy gh:oppai-lab/seme my-project
cd my-project
git init -b main
make setup
```

Copier asks for:

| Question | Default |
| --- | --- |
| Package name (`my_project`) | required |
| Project type: `library`, `application`, `internal` | `library` |
| Description | `A Python project.` |
| Author name and email | required / blank |
| Minimum Python version | `3.12` |
| License: `Apache-2.0`, `MIT`, `proprietary` | `Apache-2.0` |
| Copyright holder | the author name |
| Dependabot for `uv.lock` (weekly upgrade PRs on GitHub) | no |

| Type | What changes |
| --- | --- |
| `library` | Distributable package with `py.typed`. |
| `application` | argparse CLI in `__main__.py`, a `[project.scripts]` entry point, CLI tests. |
| `internal` | Importable package with `py.typed`, not meant for publishing. |

`proprietary` ships no `LICENSE`, sets `license = "LicenseRef-Proprietary"` and the
`Private :: Do Not Upload` classifier, so an accidental PyPI upload fails server-side.

To avoid retyping your details, put them in `~/.config/copier/settings.yml`
(on macOS, `~/Library/Application Support/copier/settings.yml`):

```yaml
defaults:
  author_name: Your Name
  author_email: you@example.com
```

## Keep projects up to date

Every generated project records its answers in `.copier-answers.yml`. When the template
improves, tag a release here (`git tag v2.1.0 && git push --tags`) and run in the project:

```bash
uvx copier update
```

## What a generated project contains

- **uv** for Python, environment and a committed `uv.lock`; `uv_build` as build backend.
- **Ruff** (format and a broad lint set), **ty** (every diagnostic is an error), **pytest** in
  strict mode with warnings as errors and a 100% branch-coverage gate.
- `make check` as the single quality gate; **prek** (`prek.toml`, built-in hooks run in
  parallel) checks staged files on commit and runs the full gate on push. Every command runs `uv run --locked`, so `uv.lock` is never rewritten silently.
- VS Code settings, direnv, EditorConfig; optionally Dependabot for `uv.lock`.

Its own `CONTRIBUTING.md` documents the workflow in detail.

## Developing the template

The project sources live in `template/` (files ending in `.jinja` are rendered); the questions
in `copier.yml`. `tests/test_template.py` renders every variant and checks the result:

```bash
make sync
make test-fast   # rendering checks, a few seconds
make check       # also runs make setup + make check inside each generated project type
```

## License

[Apache-2.0](LICENSE). Projects generated from this template choose their own license.
