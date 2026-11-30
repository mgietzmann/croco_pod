"""Log the Copernicus Marine Toolbox in from a workspace secrets file.

Design: alligator/design/copernicus_login.md.
"""

import contextlib
import io
import logging
import subprocess
from pathlib import Path

import copernicusmarine

WORKSPACE = Path(__file__).resolve().parent.parent
DEFAULT_SECRETS = WORKSPACE / ".secrets" / "copernicusmarine.env"
USER_KEY = "COPERNICUSMARINE_SERVICE_USERNAME"
PASSWORD_KEY = "COPERNICUSMARINE_SERVICE_PASSWORD"
FORMAT_HINT = f"{USER_KEY}=...\n{PASSWORD_KEY}=..."


def _read_secrets(path: Path) -> dict[str, str]:
    """KEY=value lines; blank lines, '#' comments, 'export ' and quotes are allowed."""
    values = {}
    for line in path.read_text().splitlines():
        line = line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, _, value = line.removeprefix("export ").partition("=")
        values[key.strip()] = value.strip().strip("'\"")
    return values


def _is_git_ignored(path: Path) -> bool:
    """True only if git, run in the file's folder, reports the file as ignored."""
    result = subprocess.run(
        ["git", "check-ignore", "-q", str(path)],
        cwd=path.parent,
        capture_output=True,
        check=False,  # exit 1 = not ignored, 128 = not in a repository: both mean "refuse"
    )
    return result.returncode == 0


def _credentials(path: Path) -> tuple[str, str]:
    if not path.is_file():
        raise FileNotFoundError(
            f"no secrets file at {path}; create it with two lines:\n{FORMAT_HINT}"
        )
    if not _is_git_ignored(path):
        raise RuntimeError(
            f"{path} is not ignored by git; add its folder to .gitignore first"
        )
    values = _read_secrets(path)
    missing = [k for k in (USER_KEY, PASSWORD_KEY) if not values.get(k)]
    if missing:
        raise ValueError(f"{path} lacks {', '.join(missing)}; expected:\n{FORMAT_HINT}")
    return values[USER_KEY], values[PASSWORD_KEY]


def _quiet_toolbox(**kwargs) -> bool:
    """Call copernicusmarine.login with all its console and log output swallowed."""
    logger = logging.getLogger("copernicusmarine")
    level = logger.level
    logger.setLevel(logging.CRITICAL + 1)
    try:
        with (
            contextlib.redirect_stdout(io.StringIO()),
            contextlib.redirect_stderr(io.StringIO()),
        ):
            return bool(copernicusmarine.login(**kwargs))
    finally:
        logger.setLevel(level)


def login(secrets: str | Path | None = None, check_only: bool = False) -> bool:
    """Log the toolbox in from the secrets file, then check the stored login.

    Args:
        secrets: secrets file; None = <workspace>/.secrets/copernicusmarine.env.
        check_only: only check the stored login; read no secrets file, write nothing.

    Returns:
        True if the credentials are valid.

    Raises:
        FileNotFoundError: no secrets file.
        RuntimeError: git does not ignore the secrets file.
        ValueError: a key is missing or empty.
    """
    if not check_only:
        username, password = _credentials(Path(secrets) if secrets else DEFAULT_SECRETS)
        _quiet_toolbox(username=username, password=password, force_overwrite=True)
    return _quiet_toolbox(check_credentials_valid=True)
