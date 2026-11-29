"""Create a new CROCO configuration folder. Design: alligator/design/seed.md."""

import os
import shutil
import stat
import tempfile
from pathlib import Path

GITIGNORE = """\
*
!.gitignore
!jobcomp
!*.h
!*.F
!*.F90
!*.in
!*.md
!*.py
"""


def _croco_dir() -> Path:
    value = os.environ.get("CROCO_DIR")
    if not value:
        raise RuntimeError("CROCO_DIR is not set; run inside the croco_pod container")
    return Path(value)


def _sources(croco_dir: Path, croco_in: str | None) -> dict[str, Path]:
    ocean = croco_dir / "OCEAN"
    if croco_in is None:
        croco_in_src = ocean / "croco.in"
    else:
        croco_in_src = croco_dir / "TEST_CASES" / f"croco.in.{croco_in}"
    sources = {
        "cppdefs.h": ocean / "cppdefs.h",
        "param.h": ocean / "param.h",
        "jobcomp": ocean / "jobcomp",
        "croco.in": croco_in_src,
    }
    for src in sources.values():
        if not src.is_file():
            raise FileNotFoundError(f"{src} not found; check the --croco-in suffix")
    return sources


def seed_config(dest: str | Path, croco_in: str | None = None) -> dict[Path, Path]:
    """Create configuration folder ``dest`` with the files a configuration owns.

    Copies cppdefs.h, param.h and jobcomp from $CROCO_DIR/OCEAN and croco.in from
    $CROCO_DIR/TEST_CASES/croco.in.<croco_in> (or OCEAN/croco.in), all unchanged,
    and writes a whitelist .gitignore. On failure nothing is left behind.

    Args:
        dest: folder to create; must not exist.
        croco_in: suffix of a TEST_CASES/croco.in.<suffix> file, or None.

    Returns:
        {copied file in dest: its source file}.

    Raises:
        FileExistsError: dest exists.
        FileNotFoundError: a source file, or dest's parent folder, does not exist.
        RuntimeError: CROCO_DIR is not set.
    """
    dest = Path(dest).absolute()
    if dest.exists():
        raise FileExistsError(f"{dest} exists; pick a new name")
    if not dest.parent.is_dir():
        raise FileNotFoundError(f"{dest.parent} does not exist; create it first")
    sources = _sources(_croco_dir(), croco_in)

    tmp = Path(tempfile.mkdtemp(prefix=f".{dest.name}.", dir=dest.parent))
    try:
        for name, src in sources.items():
            shutil.copyfile(src, tmp / name)
        jobcomp = tmp / "jobcomp"
        jobcomp.chmod(
            jobcomp.stat().st_mode | stat.S_IXUSR | stat.S_IXGRP | stat.S_IXOTH
        )
        (tmp / ".gitignore").write_text(GITIGNORE)
        tmp.chmod(0o755)
        tmp.rename(dest)
    except BaseException:
        shutil.rmtree(tmp, ignore_errors=True)
        raise
    return {dest / name: src for name, src in sources.items()}
