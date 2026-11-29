"""Tests for alligator.seed, one per Behaviour step / failure case in design/seed.md."""

import filecmp
import os
import re
import shutil
import subprocess
from pathlib import Path

import pytest

from alligator import seed
from alligator.seed import seed_config

CROCO_DIR = Path(os.environ["CROCO_DIR"])
OCEAN = CROCO_DIR / "OCEAN"
CLI = shutil.which("croco-seed")  # console script from pyproject.toml


def _same(a: Path, b: Path) -> bool:
    return filecmp.cmp(a, b, shallow=False)


def _leftovers(parent: Path) -> list[str]:
    return sorted(p.name for p in parent.iterdir())


# --- Step 1: failures --------------------------------------------------------


def test_refuses_existing_dest(tmp_path):
    (tmp_path / "cfg").mkdir()
    with pytest.raises(FileExistsError):
        seed_config(tmp_path / "cfg")
    assert _leftovers(tmp_path) == ["cfg"]
    assert list((tmp_path / "cfg").iterdir()) == []


def test_refuses_missing_croco_in(tmp_path):
    with pytest.raises(FileNotFoundError, match="croco.in.NoSuchCase"):
        seed_config(tmp_path / "cfg", croco_in="NoSuchCase")
    assert _leftovers(tmp_path) == []


def test_refuses_missing_parent(tmp_path):
    with pytest.raises(FileNotFoundError):
        seed_config(tmp_path / "nope" / "cfg")
    assert _leftovers(tmp_path) == []


def test_refuses_unset_croco_dir(tmp_path, monkeypatch):
    monkeypatch.delenv("CROCO_DIR")
    with pytest.raises(RuntimeError, match="CROCO_DIR"):
        seed_config(tmp_path / "cfg")
    assert _leftovers(tmp_path) == []


# --- Step 2: copies ----------------------------------------------------------


def test_copies_unchanged_with_test_case_croco_in(tmp_path):
    dest = tmp_path / "cfg"
    seed_config(dest, croco_in="Basin")
    assert _same(dest / "cppdefs.h", OCEAN / "cppdefs.h")
    assert _same(dest / "param.h", OCEAN / "param.h")
    assert _same(dest / "jobcomp", OCEAN / "jobcomp")
    assert _same(dest / "croco.in", CROCO_DIR / "TEST_CASES" / "croco.in.Basin")


def test_default_croco_in_is_ocean(tmp_path):
    dest = tmp_path / "cfg"
    seed_config(dest)
    assert _same(dest / "croco.in", OCEAN / "croco.in")


def test_jobcomp_is_executable(tmp_path):
    dest = tmp_path / "cfg"
    seed_config(dest)
    assert os.access(dest / "jobcomp", os.X_OK)


def test_returns_copied_to_source(tmp_path):
    dest = tmp_path / "cfg"
    result = seed_config(dest, croco_in="Basin")
    assert result == {
        dest / "cppdefs.h": OCEAN / "cppdefs.h",
        dest / "param.h": OCEAN / "param.h",
        dest / "jobcomp": OCEAN / "jobcomp",
        dest / "croco.in": CROCO_DIR / "TEST_CASES" / "croco.in.Basin",
    }


# --- Step 3: .gitignore ------------------------------------------------------


def test_gitignore_content(tmp_path):
    dest = tmp_path / "cfg"
    seed_config(dest)
    lines = (dest / ".gitignore").read_text().split()
    assert lines == [
        "*",
        "!.gitignore",
        "!jobcomp",
        "!*.h",
        "!*.F",
        "!*.F90",
        "!*.in",
        "!*.md",
        "!*.py",
    ]


def test_gitignore_tracks_only_owned_files(tmp_path):
    dest = tmp_path / "cfg"
    seed_config(dest)
    # what a compile and run leave behind, plus a local source override and notes
    (dest / "Compile").mkdir()
    for name in [
        "Compile/step2d.F",
        "Compile/param.h",
        "croco",
        "basin_his.nc",
        "compile.log",
        "namelist_pisces_ref",
        "step2d.F",
        "NOTES.md",
    ]:
        (dest / name).write_text("x")
    subprocess.run(["git", "init", "-q"], cwd=dest, check=True)
    out = subprocess.run(
        ["git", "status", "--porcelain", "-uall"],
        cwd=dest,
        capture_output=True,
        text=True,
        check=True,
    ).stdout
    tracked = sorted(line[3:] for line in out.splitlines())
    assert tracked == [
        ".gitignore",
        "NOTES.md",
        "cppdefs.h",
        "croco.in",
        "jobcomp",
        "param.h",
        "step2d.F",
    ]


# --- Step 4 / Result ---------------------------------------------------------


def test_result_holds_exactly_five_files(tmp_path):
    dest = tmp_path / "cfg"
    seed_config(dest)
    assert _leftovers(dest) == [
        ".gitignore",
        "cppdefs.h",
        "croco.in",
        "jobcomp",
        "param.h",
    ]
    assert _leftovers(tmp_path) == ["cfg"]


def test_failure_mid_copy_leaves_nothing(tmp_path, monkeypatch):
    calls = []

    def flaky_copy(src, dst):
        calls.append(src)
        if len(calls) == 3:
            raise OSError("disk full")
        return shutil.copyfile(src, dst)

    monkeypatch.setattr(seed.shutil, "copyfile", flaky_copy)
    with pytest.raises(OSError, match="disk full"):
        seed_config(tmp_path / "cfg")
    assert _leftovers(tmp_path) == []


# --- CLI ---------------------------------------------------------------------


def _cli(*args):
    return subprocess.run([CLI, *args], check=False, capture_output=True, text=True)


def test_cli_installed():
    assert CLI is not None, "croco-seed not on PATH; run uv sync"


def test_cli_success(tmp_path):
    r = _cli(str(tmp_path / "cfg"), "--croco-in", "Basin")
    assert r.returncode == 0
    assert "croco.in.Basin" in r.stdout
    assert len(r.stdout.splitlines()) == 4


def test_cli_failure(tmp_path):
    (tmp_path / "cfg").mkdir()
    r = _cli(str(tmp_path / "cfg"))
    assert r.returncode != 0
    assert r.stderr.startswith("error:") and "exists" in r.stderr


# --- End to end --------------------------------------------------------------


@pytest.mark.slow
def test_seeded_basin_compiles_and_runs(tmp_path):
    dest = tmp_path / "basin"
    seed_config(dest, croco_in="Basin")
    # by hand after seeding: pick the case, shorten the run
    cpp = (dest / "cppdefs.h").read_text()
    cpp = cpp.replace("#undef  BASIN ", "#define BASIN ").replace(
        "#define REGIONAL ", "#undef  REGIONAL "
    )
    (dest / "cppdefs.h").write_text(cpp)
    cin = (dest / "croco.in").read_text()
    (dest / "croco.in").write_text(
        re.sub(r"\n(\s+)3240(\s+9600)", r"\n\g<1> 100\2", cin, count=1)
    )

    subprocess.run(
        ["./jobcomp", "--jobs", "8"], cwd=dest, check=True, capture_output=True
    )
    run = subprocess.run(
        ["./croco", "croco.in"], cwd=dest, capture_output=True, text=True, check=True
    )
    assert "MAIN: DONE" in run.stdout
    # step-100 line of the stock BASIN case, from the CROCO log of the reference run
    step100 = (
        "100    11.11111 1.280840106E-05-3.3159966E+00-3.3159838E+00 5.0400000E+16"
    )
    assert step100 in run.stdout
