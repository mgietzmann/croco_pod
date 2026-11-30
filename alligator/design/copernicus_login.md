# copernicus_login

**Status:** implemented

## Table of Contents

- [copernicus_login](#copernicus_login)
  - [Table of Contents](#table-of-contents)
  - [Purpose](#purpose)
  - [Scope](#scope)
  - [Background](#background)
  - [Decisions](#decisions)
  - [Design](#design)
    - [Secrets file](#secrets-file)
    - [Interface](#interface)
    - [Behaviour](#behaviour)
    - [Rebuilds](#rebuilds)
    - [Tests](#tests)

## Purpose

Log the Copernicus Marine Toolbox (`copernicusmarine`, in `uv.lock`) in from a credentials file the user
keeps in the workspace, so downloads (GLORYS and other CMEMS products, including croco_pytools'
`download_mercator.py`) work in every session and survive container rebuilds. The credentials are never
committed and never printed.

## Scope

Covers reading the secrets file, checking that git ignores it, logging the toolbox in, checking the
credentials are valid, and re-running after a rebuild.

Does not cover:
- downloading data: the toolbox itself, or the script that needs the data;
- creating a Copernicus Marine account: done by the user on the Copernicus Marine website;
- other services' credentials: each gets its own doc if it is ever needed.

## Background

The toolbox stores a login in `$HOME/.copernicusmarine/.copernicusmarine-credentials`
(`copernicusmarine login --help`, v2.5.2). In this container `$HOME` is rebuilt with the image; only
`~/.claude` is a volume (`.devcontainer/devcontainer.json`, `mounts`). So a login made by hand is lost
on every rebuild, while files in the workspace persist.

## Decisions

- Chose a workspace secrets file + the toolbox's own `login` over passing credentials on every call,
  because every toolbox call (ours and croco_pytools') then works unchanged.
- Chose the toolbox's own environment-variable names as the file's keys, because the same file can then
  also be `source`d in a shell, and there is one name for each thing.
- Chose refusing to run when git does not ignore the secrets file over warning, because a committed
  password cannot be taken back.
- Chose re-running from `postCreateCommand` (skipping quietly when there is no secrets file) over a
  manual step after each rebuild, because a forgotten login fails later, in the middle of a download.
- Chose never printing the username or password, only "valid" / "invalid", because the output ends up
  in terminals, logs and chats.

## Design

### Secrets file

`<workspace>/.secrets/copernicusmarine.env`, created by the user:

```sh
COPERNICUSMARINE_SERVICE_USERNAME=...
COPERNICUSMARINE_SERVICE_PASSWORD=...
```

`.secrets/` is added to the repository's `.gitignore` (whole folder, so later secrets are covered too).
`<workspace>` is the repository root (the parent of the `alligator` package).

### Interface

```python
alligator.copernicus_login.login(secrets=None, check_only=False) -> bool
```

| Argument | Meaning |
|---|---|
| `secrets` | path to the secrets file; `None` = `<workspace>/.secrets/copernicusmarine.env` |
| `check_only` | only check the stored login is valid; read no secrets file, write nothing |

Returns whether the credentials are valid. CLI: `croco-copernicus-login [--secrets FILE] [--check]
[--if-present]` (`alligator/cli/copernicus_login.py`). `--if-present`: exit 0 without doing anything
when the secrets file does not exist (for `postCreateCommand`). Exit code 0 = valid, 1 = invalid or
error.

### Behaviour

1. Unless `check_only`: fail if the secrets file is missing (the message says where to put it and shows
   the two-line format, without values), if either key is missing or empty, or if
   `git check-ignore` does not report the file as ignored.
2. Log in: `copernicusmarine.login(username=..., password=..., force_overwrite=True)`, which writes the
   toolbox's credentials file under `$HOME/.copernicusmarine`.
3. Check: `copernicusmarine.login(check_credentials_valid=True)`.
4. Print one line, `Copernicus Marine credentials: valid` or `... invalid`; never the username or
   password, and no toolbox output that contains them.

### Rebuilds

`postCreateCommand` becomes `uv sync --locked && croco-copernicus-login --if-present`, so a rebuild with
a secrets file in place logs in again; without one it prints nothing.

### Tests

`alligator/tests/test_copernicus_login.py`, no network: the toolbox's `login` is replaced by a fake.
Cases: missing file, missing key, file not ignored by git (in a temporary git repository), successful
login, invalid credentials, `--if-present` with no file, and that no output contains the password.
