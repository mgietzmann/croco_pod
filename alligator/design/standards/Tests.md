# Tests Standard

**Status:** drafted

## Table of Contents

- [Tests Standard](#tests-standard)
  - [Table of Contents](#table-of-contents)
  - [Purpose](#purpose)
  - [Scope](#scope)
  - [Decisions](#decisions)
  - [Design](#design)
    - [Layout and running](#layout-and-running)
    - [What gets a test](#what-gets-a-test)
    - [Rules](#rules)

## Purpose

Show that each alligator module does what its design doc says, fast enough to run before every commit.

## Scope

Covers automated tests for alligator modules and their CLI commands.

Does **not** cover how the code is written (see [Code.md](Code.md)), or checking a model run's physics,
which is done per run and recorded with that run.

## Decisions

- **pytest over `unittest`.** Plain `assert`, `tmp_path` and `monkeypatch` keep tests short. It is in
  the `dev` group of `pyproject.toml`.
- **Tests come from the design doc, not the code.** Each Behaviour step and each failure case in the doc
  gets a test, so a test fails when the code drifts from the agreed design.
- **Fast by default, slow on request.** Tests that compile or run CROCO are marked `slow` and skipped
  unless asked for, so the default run takes seconds.
- **Expected values from outside the code.** A number is checked against a hand calculation, a CROCO log
  line or the source file, never against a value the code itself produced earlier.
- **Results live in the commit or PR**, not in the design doc (see [design/README.md](../README.md#process)).

## Design

### Layout and running

```
alligator/tests/
├── conftest.py          # shared fixtures, the `slow` marker
└── test_<module>.py     # one per module
```

```sh
pytest alligator/tests                # fast tests
pytest alligator/tests --runslow      # also compile/run CROCO
```

### What gets a test

| From the design doc | Test |
|---|---|
| each Behaviour step | the step's effect, checked directly (file exists, bytes equal, value matches) |
| each failure case | the right exception, and nothing left behind |
| the CLI command (the installed `croco-<tool>`) | exit code 0 on success, non-zero with a message on stderr on failure |
| end to end (when the module feeds CROCO) | `slow`: compile and run a small test case, expect `MAIN: DONE` |

### Rules

| Rule | Example |
|---|---|
| Write only under `tmp_path`; never in the workspace or `/opt` | `seed_config(tmp_path / "cfg")` |
| Real `$CROCO_DIR` files may be read, never changed | `filecmp.cmp(out / "param.h", croco / "OCEAN/param.h", shallow=False)` |
| Environment changes via `monkeypatch`, never `os.environ[...] =` | `monkeypatch.setenv("CROCO_DIR", str(fake))` |
| One behaviour per test; name says which | `test_refuses_existing_dest` |
| No network | |
| Float checks with an explicit tolerance and a reason | `assert ke == pytest.approx(1.2808e-05, rel=1e-6)  # log prints 10 digits` |
