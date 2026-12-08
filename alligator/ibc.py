"""Initial and boundary files from an ocean reanalysis with croco_pytools, fixed and checked.
Design: alligator/design/ibc.md."""

import ast
import configparser
import logging
import os
import subprocess
import sys
import time
from pathlib import Path

import netCDF4
import numpy as np

log = logging.getLogger(__name__)

SCRIPTS = {"ini": "make_ini.py", "bry": "make_bry.py"}
SHIFT_DAYS = 0.5  # daily means stamped 00:00 -> mid-day
SHIFT_ATTR = "alligator_bry_time_shift_days"
FIX_ATTR = "alligator_uv_depth_mean_fix"
FILL = 1e30  # |value| above this counts as a fill value
MAX_SPEED = 3.0  # [m/s] |u|, |v| above this fails the checks
RANGED = ("temp", "salt", "u", "v")


# --- ibc.ini and environment -------------------------------------------------


def _value(text: str):
    """An ibc.ini value typed as pytools types it (numbers, lists, dicts, else str)."""
    try:
        return ast.literal_eval(text.strip())
    except (ValueError, SyntaxError):
        return text.strip()


def _prepro() -> Path:
    value = os.environ.get("PYTOOLS_DIR")
    if not value:
        raise RuntimeError("PYTOOLS_DIR is not set; run inside the croco_pod container")
    return Path(value) / "prepro"


def _read_ini(ini_path: Path, prepro: Path) -> dict:
    cp = configparser.ConfigParser()
    cp.optionxform = str
    cp.read(ini_path)

    def get(section: str, key: str):
        try:
            return _value(cp[section][key])
        except KeyError:
            raise ValueError(f"{ini_path}: [{section}] {key} is missing") from None

    obc = get("IBC_Options", "obc_dict")
    if not isinstance(obc, dict):
        # a bad ibc.ini value, reported like the other ibc.ini errors
        raise ValueError(f"{ini_path}: obc_dict must be a dict, got {obc!r}")  # noqa: TRY004
    # pytools runs in prepro/, so a relative croco_files_dir is relative to it
    files_dir = prepro / str(get("Croco_Files", "croco_files_dir"))
    return {
        "files_dir": files_dir,
        "grd": files_dir / f"{get('Croco_Files', 'croco_grd_prefix')}.nc",
        "ini": str(get("Croco_Files", "croco_ini_prefix")),
        "bry": str(get("Croco_Files", "croco_bry_prefix")),
        "edges": [edge for edge, is_open in obc.items() if is_open],
        "uv_conserv": get("IBC_Options", "uv_conserv"),
        "freq": str(get("IBC_Input_Files", "ibc_freq")),
    }


def _read_grid(grid: Path) -> tuple[np.ndarray, np.ndarray]:
    with netCDF4.Dataset(grid) as g:
        g.set_auto_mask(False)
        h = np.asarray(g["h"][:], dtype=float)
        wet = np.asarray(g["mask_rho"][:]) > 0
    return h, wet


# --- Steps 2-4: pytools ------------------------------------------------------


def _run_pytools(script: str, ini_path: Path, prepro: Path) -> None:
    log_path = ini_path.parent / f"{Path(script).stem}.log"
    with open(log_path, "w") as f:
        r = subprocess.run(
            [sys.executable, script, str(ini_path)],
            cwd=prepro,
            stdout=f,
            stderr=subprocess.STDOUT,
            check=False,
        )
    text = log_path.read_text(errors="replace")
    if r.returncode != 0 or "ERROR" in text or "Traceback" in text:
        raise RuntimeError(f"{script} failed (exit {r.returncode}); see {log_path}")
    log.info(f"{script}: ok ({log_path})")


def _find_output(files_dir: Path, prefix: str, since: float) -> Path:
    found = sorted(
        p for p in files_dir.glob(f"{prefix}*.nc") if p.stat().st_mtime >= since
    )
    if len(found) != 1:
        names = ", ".join(p.name for p in found) or "none"
        raise RuntimeError(
            f"expected one {prefix}*.nc in {files_dir} written by pytools, found: {names}"
        )
    return found[0]


# --- Step 5: boundary time shift ---------------------------------------------


def _shift_bry_time(path: Path) -> None:
    with netCDF4.Dataset(path, "a") as d:
        if SHIFT_ATTR in d.ncattrs():
            log.info(f"{path.name} bry_time: already shifted, skipped")
            return
        t = d["bry_time"]
        units = getattr(t, "units", "")
        if not units.startswith("days"):
            raise ValueError(
                f"{path}: bry_time units {units!r}, expected days since ..."
            )
        t[:] = np.asarray(t[:], dtype=float) + SHIFT_DAYS
        d.setncattr(SHIFT_ATTR, SHIFT_DAYS)
        log.info(
            f"{path.name} bry_time: +{SHIFT_DAYS} day, {len(t)} records, "
            f"{t[0]:.2f} to {t[-1]:.2f} {units}"
        )


# --- Step 6: depth-mean fix --------------------------------------------------


def _layer_shares(h: np.ndarray, hc: float, cs_w: np.ndarray) -> np.ndarray:
    """Share of the water column in each s-layer (NEW_S_COORD), shape (N, *h.shape)."""
    n = len(cs_w) - 1
    sc_w = (np.arange(n + 1) - n) / n
    shape = (n + 1,) + (1,) * h.ndim
    z0 = (hc * sc_w.reshape(shape) + h * cs_w.reshape(shape)) / (hc + h)
    return np.diff(z0, axis=0)


def _fix_targets(kind: str, h: np.ndarray, edges: list[str]) -> list[tuple]:
    """(variable, its depth-mean variable, h at its points) for one file kind."""
    hu = 0.5 * (h[:, 1:] + h[:, :-1])
    hv = 0.5 * (h[1:, :] + h[:-1, :])
    if kind == "ini":
        return [("u", "ubar", hu), ("v", "vbar", hv)]
    at_edge = {
        "west": (hu[:, 0], hv[:, 0]),
        "east": (hu[:, -1], hv[:, -1]),
        "south": (hu[0, :], hv[0, :]),
        "north": (hu[-1, :], hv[-1, :]),
    }
    targets = []
    for edge in edges:
        h_u, h_v = at_edge[edge]
        targets += [
            (f"u_{edge}", f"ubar_{edge}", h_u),
            (f"v_{edge}", f"vbar_{edge}", h_v),
        ]
    return targets


def _absmax(a: np.ndarray) -> float:
    """max |a| over finite values (NaN if none); for the summaries."""
    finite = np.abs(a[np.isfinite(a)])
    return float(finite.max()) if finite.size else float("nan")


def _fix_depth_mean(path: Path, targets: list[tuple]) -> None:
    with netCDF4.Dataset(path, "a") as d:
        d.set_auto_mask(False)
        if FIX_ATTR in d.ncattrs():
            log.info(f"{path.name}: depth-mean fix already applied, skipped")
            return
        coord = d.getncattr("VertCoordType") if "VertCoordType" in d.ncattrs() else None
        if coord != "NEW":
            raise ValueError(
                f"{path}: VertCoordType {coord!r}; the depth-mean fix supports only "
                "NEW_S_COORD files (VertCoordType = NEW)"
            )
        hc = float(np.asarray(d["hc"][:]).ravel()[0])
        cs_w = np.asarray(d["Cs_w"][:], dtype=float)
        for name, bar, h_at in targets:
            a = np.asarray(d[name][:], dtype=float)
            mean = (a * _layer_shares(h_at, hc, cs_w)).sum(axis=1, keepdims=True)
            new = a - mean + np.asarray(d[bar][:], dtype=float)[:, None]
            log.info(
                f"{path.name} {name}: max |change| {_absmax(new - a):.3f} m/s, "
                f"max |{name}| {_absmax(a):.3f} -> {_absmax(new):.3f}"
            )
            d[name][:] = new
        d.setncattr(FIX_ATTR, 1)


# --- Step 7: checks ----------------------------------------------------------


def _bad(a: np.ndarray) -> np.ndarray:
    return ~np.isfinite(a) | (np.abs(a) > FILL)


def _value_problems(label: str, name: str, a: np.ndarray) -> list[str]:
    """NaN/fill anywhere in a; |value| > MAX_SPEED for u, v; logs ranges."""
    bad = _bad(a)
    if bad.any():
        return [f"{label}: {int(bad.sum())} wet values NaN or fill"]
    if a.size == 0:
        return []
    if name in RANGED:
        log.info(f"{label}: {a.min():.3f} to {a.max():.3f}")
    if name in ("u", "v"):
        return _speed_problems(label, a)
    return []


def _speed_problems(label: str, a: np.ndarray) -> list[str]:
    fast = int((np.abs(a[~_bad(a)]) > MAX_SPEED).sum())
    if fast:
        return [f"{label}: {fast} values with |value| > {MAX_SPEED} m/s"]
    return []


def _check_ini(path: Path, wet: np.ndarray) -> list[str]:
    wet_u = wet[:, 1:] & wet[:, :-1]
    wet_v = wet[1:, :] & wet[:-1, :]
    where = {"zeta": wet, "temp": wet, "salt": wet, "ubar": wet_u, "u": wet_u}
    where |= {"vbar": wet_v, "v": wet_v}
    problems = []
    with netCDF4.Dataset(path) as d:
        d.set_auto_mask(False)
        for name, m in where.items():
            a = np.asarray(d[name][:], dtype=float)[..., m]
            problems += _value_problems(f"{path.name} {name}", name, a)
    return problems


def _check_velocity_edge(label: str, name: str, a: np.ndarray) -> list[str]:
    bad = _bad(a)
    if bad.all() or np.ptp(a[~bad]) == 0:
        return [f"{label}: all NaN/fill or constant"]
    if name in ("u", "v"):
        good = a[~bad]
        log.info(f"{label}: {good.min():.3f} to {good.max():.3f}")
        return _speed_problems(label, a)
    return []


def _check_bry(path: Path, wet: np.ndarray, edges: list[str]) -> list[str]:
    wet_edge = {"west": wet[:, 0], "east": wet[:, -1], "south": wet[0, :]}
    wet_edge["north"] = wet[-1, :]
    problems = []
    with netCDF4.Dataset(path) as d:
        d.set_auto_mask(False)
        for edge in edges:
            for name in ("zeta", "temp", "salt"):
                a = np.asarray(d[f"{name}_{edge}"][:], dtype=float)[..., wet_edge[edge]]
                problems += _value_problems(f"{path.name} {name}_{edge}", name, a)
            for name in ("ubar", "vbar", "u", "v"):
                a = np.asarray(d[f"{name}_{edge}"][:], dtype=float)
                problems += _check_velocity_edge(f"{path.name} {name}_{edge}", name, a)
    return problems


# --- Public ------------------------------------------------------------------


def make_ibc(
    ini_path: str | Path, *, ini: bool = True, bry: bool = True
) -> dict[str, Path]:
    """Make a configuration's initial and boundary files with croco_pytools, fixed and checked.

    Runs pytools' make_ini.py / make_bry.py on ``ini_path`` (logs make_ini.log /
    make_bry.log next to it), then shifts daily boundary records to mid-day, applies the
    depth-mean fix (uv_conserv = 1) and checks the files. Step summaries are logged
    (logger ``alligator.ibc``, level INFO). Rerunning the post-processing on the same
    files changes nothing.

    Args:
        ini_path: pytools ibc.ini; its croco_files_dir holds the grid and gets the files.
        ini: make the initial file.
        bry: make the boundary file.

    Returns:
        {"ini": path, "bry": path} of the files made.

    Raises:
        FileNotFoundError: ibc.ini or the grid is missing.
        RuntimeError: PYTOOLS_DIR is not set; a pytools script failed (exit code, or
            ERROR / Traceback in its log); its output file was not found or not unique.
        ValueError: ibc.ini lacks a needed key; a file is not NEW_S_COORD; the checks
            failed (the message lists the problems).
    """
    ini_path = Path(ini_path).absolute()
    if not ini_path.is_file():
        raise FileNotFoundError(f"{ini_path} not found")
    prepro = _prepro()
    cfg = _read_ini(ini_path, prepro)
    if not cfg["grd"].is_file():
        raise FileNotFoundError(f"grid {cfg['grd']} not found; check croco_files_dir")

    made = {}
    for kind, wanted in (("ini", ini), ("bry", bry)):
        if not wanted:
            continue
        start = time.time()
        _run_pytools(SCRIPTS[kind], ini_path, prepro)
        made[kind] = _find_output(cfg["files_dir"], cfg[kind], start)

    h, wet = _read_grid(cfg["grd"])
    if "bry" in made and cfg["freq"] == "1D":
        _shift_bry_time(made["bry"])
    if cfg["uv_conserv"] == 1:
        for kind, path in made.items():
            _fix_depth_mean(path, _fix_targets(kind, h, cfg["edges"]))

    problems = []
    if "ini" in made:
        problems += _check_ini(made["ini"], wet)
    if "bry" in made:
        problems += _check_bry(made["bry"], wet, cfg["edges"])
    if problems:
        raise ValueError("checks failed:\n  " + "\n  ".join(problems))
    return made
