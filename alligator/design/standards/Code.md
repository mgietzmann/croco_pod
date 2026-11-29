# Code Standard

**Status:** drafted

## Table of Contents

- [Code Standard](#code-standard)
  - [Table of Contents](#table-of-contents)
  - [Purpose](#purpose)
  - [Scope](#scope)
  - [Decisions](#decisions)
  - [Design](#design)
    - [Layout](#layout)
    - [Rules](#rules)
    - [Checks before commit](#checks-before-commit)
    - [CLI template](#cli-template)

## Purpose

Keep alligator code small, predictable and traceable to its design doc, so any module can be read,
trusted and changed without reading the rest of the library.

## Scope

Covers how alligator modules and their `croco-<tool>` commands are written.

Does **not** cover design docs (see [Design-docs.md](Design-docs.md)), tests (see [Tests.md](Tests.md)),
or the toolchain and environment (see [CLAUDE.md](../../../CLAUDE.md#the-one-toolchain-rule)).

## Decisions

- **One module per design doc.** `alligator/<module>.py` ↔ `design/<module>.md`; the doc is the reference.
- **Library returns, CLI talks.** Functions return values or raise; only the CLI prints and sets the
  exit code. Keeps functions usable from scripts and notebooks.
- **CLI inside the package, as console scripts.** `alligator/cli/<module>.py` holds `main()`;
  `[project.scripts]` in `pyproject.toml` maps `croco-<tool>` to it and uv puts it on PATH. Chose this over
  scripts in `bin/` because the CLI is then linted, tested and installed with the library.
- **Standard library + what is already in `pyproject.toml`.** A new dependency is added with `uv add`
  (recorded in `uv.lock`), never an ad-hoc `pip install`.
- **Use croco_pytools where it covers the job.** alligator fills gaps; it does not re-implement pytools.
- **Paths from the environment.** `$CROCO_DIR`, `$PYTOOLS_DIR`, `$CROCO_CONFIGS` are read at call time,
  never hard-coded, so the same code works after the image layout changes.
- **ruff for lint and format, over hand-kept style rules.** One command settles style; reviews skip it.
- **Cognitive complexity ≤ 15 per function, checked by complexipy.** Past that a function is hard to hold
  in your head; split it instead of raising the limit.
- **Tool settings in `pyproject.toml` at the repo root.** One source for ruff and complexipy settings;
  this doc states the rules, the file holds the switches.
- **No partial results.** A function that fails leaves nothing behind, so a half-made folder or file is
  never mistaken for a good one.

## Design

### Layout

```
alligator/
├── __init__.py
├── <module>.py          # one per design doc
├── cli/
│   └── <module>.py      # main() for croco-<tool>
└── tests/
    └── test_<module>.py # see Tests.md
```

```toml
# pyproject.toml
[project.scripts]
croco-<tool> = "alligator.cli.<module>:main"
```

After adding a command: `uv sync` (puts it in `/opt/venv/bin`).

### Rules

| Rule | Example |
|---|---|
| `ruff check` and `ruff format --check` pass | no `# noqa` without a comment saying why |
| `complexipy` reports no function above 15 | split a long loop body into a `_helper` |
| Type hints on public functions | `def seed_config(dest: str \| Path, croco_in: str \| None = None) -> dict[Path, Path]:` |
| Docstring on every public function: what, args, returns, raises | one short paragraph, no essays |
| Names follow the design doc, and CROCO's own names for model fields | `zeta`, `ubar`, `temp`, not `ssh`, `u_mean`, `T` |
| SI units; units stated in docstrings where a value has them | `"""... dt: time step [s]"""` |
| Raise built-in exceptions with a message that says what to do | `FileExistsError(f"{dest} exists; pick a new name")` |
| `pathlib.Path` for paths; accept `str \| Path` | |
| Never modify inputs in place (model output, CROCO source, a config's files) unless that is the tool's job | |
| Write to a temporary location, then move into place | `tempfile.mkdtemp(dir=dest.parent)` → `rename` |
| Private helpers start with `_`; only names in the design doc are public | |

### Checks before commit

```sh
ruff format --check               # scope (alligator/) set in pyproject.toml
ruff check
complexipy alligator              # limit 15, set in pyproject.toml
pytest alligator/tests            # see Tests.md
```

### CLI template

```python
# alligator/cli/<module>.py
"""croco-<tool>: <one line>. See alligator/design/<module>.md."""
import argparse
import sys

from alligator.<module> import <function>


def main() -> int:
    p = argparse.ArgumentParser(description=__doc__)
    # arguments mirror the function's arguments
    args = p.parse_args()
    try:
        result = <function>(...)
    except (OSError, ValueError) as e:  # the exceptions the design doc lists
        print(f"error: {e}", file=sys.stderr)
        return 1
    # print the result
    return 0
```
