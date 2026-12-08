"""Tests for alligator.ibc, one per Behaviour step / failure case in design/ibc.md.

Fast tests replace croco_pytools with a fake $PYTOOLS_DIR whose make_ini.py / make_bry.py
copy small hand-built files into croco_files_dir. The grid has 4 rho rows of constant depth
h = 0.001, -0.02, 3 (as the mean of 2 and 4), 200 m, N = 2 levels, hc = 10 m,
Cs_w = [-1, -0.3, 0], so sc_w = [-1, -0.5, 0] and the one inner w-level is at
z0_1 = -(5 + 0.3 h) / (10 + h). With u = [1, 3] (bottom, top) the depth mean is
<u> = (1 + z0_1) * 1 + (-z0_1) * 3 = 1 + 2 (5 + 0.3 h) / (10 + h).
"""

import os
import shutil
import subprocess
from pathlib import Path

import netCDF4
import numpy as np
import pytest

from alligator import ibc
from alligator.ibc import make_ibc

CLI = shutil.which("croco-ibc")  # console script from pyproject.toml
INI_NAME = "croco_ini_mercator_Y2022M04.nc"
BRY_NAME = "croco_bry_mercator_.nc"

# rho rows of the grid; row 2 has h = 2, 4, 2 so h at its u-points is (2 + 4) / 2 = 3
H = np.array([[0.001] * 3, [-0.02] * 3, [2.0, 4.0, 2.0], [200.0] * 3])
# <u> = 1 + 2 (5 + 0.3 h) / (10 + h) at h = 0.001, -0.02, 3, 200 m, worked by hand:
MEAN_BY_ROW = [
    1 + 2 * 5.0003 / 10.001,  # 5 + 0.0003, 10 + 0.001
    1 + 2 * 4.994 / 9.98,  # 5 - 0.006, 10 - 0.02
    1 + 2 * 5.9 / 13,  # 5 + 0.9, 10 + 3
    1 + 2 * 65 / 210,  # 5 + 60, 10 + 200
]
UBAR = 0.5
EDGE_BAR = np.array([0.5, 0.4, 0.3, 0.2])  # ubar_west along eta_rho (not constant)

IBC_INI = """\
[Croco_Files]
croco_files_dir = {files_dir}/
croco_grd_prefix = croco_grd
croco_ini_prefix = croco_ini
croco_bry_prefix = croco_bry
croco_bry_format = FULL

[IBC_Options]
obc_dict = {{'south':1, 'north':0, 'west':1, 'east':1}}
tracers = ["temp", "salt"]
uv_conserv = {uv_conserv}

[IBC_Input_Files]
ibc_reader = mercator
ibc_freq = {freq}
"""

# fake pytools script: checks it runs in prepro/ with an absolute ibc.ini, then BODY
FAKE = """\
import configparser, os, shutil, sys
assert os.path.isdir("Modules"), "not run from prepro/"
assert os.path.isabs(sys.argv[1]), "ibc.ini path not absolute"
cp = configparser.ConfigParser()
cp.read(sys.argv[1])
out = cp["Croco_Files"]["croco_files_dir"]
print("fake pytools ran")
{body}
"""


# --- hand-built files --------------------------------------------------------


def _write(path: Path, dims: dict, variables: dict, attrs: dict | None = None) -> None:
    with netCDF4.Dataset(path, "w") as d:
        for name, n in dims.items():
            d.createDimension(name, n)
        for name, (vdims, data, *vattrs) in variables.items():
            v = d.createVariable(name, "f8", vdims)
            v[:] = data
            for key, val in (vattrs[0] if vattrs else {}).items():
                v.setncattr(key, val)
        for key, val in (attrs or {}).items():
            d.setncattr(key, val)


def _grid(path: Path, wet: np.ndarray | None = None) -> None:
    wet = np.ones_like(H) if wet is None else wet
    dims = {"eta_rho": 4, "xi_rho": 3}
    _write(
        path,
        dims,
        {"h": (("eta_rho", "xi_rho"), H), "mask_rho": (("eta_rho", "xi_rho"), wet)},
    )


def _column(n_points: int, top: float = 3.0, bottom: float = 1.0) -> np.ndarray:
    """(s_rho = 2, n_points): bottom level then top level."""
    return np.array([[bottom] * n_points, [top] * n_points])


SIGMA = {"hc": (("one",), [10.0]), "Cs_w": (("s_w",), [-1.0, -0.3, 0.0])}
NEW = {"VertCoordType": "NEW"}


def _ini_file(path: Path, attrs: dict = NEW) -> None:
    dims = {"time": 1, "s_rho": 2, "s_w": 3, "one": 1}
    dims |= {"eta_rho": 4, "xi_rho": 3, "eta_v": 3, "xi_u": 2}
    u = np.repeat(_column(2)[None, :, None, :], 4, axis=2)  # (1, 2, 4, 2)
    v = np.repeat(_column(3)[None, :, None, :], 3, axis=2)  # (1, 2, 3, 3)
    t = ("time", "s_rho", "eta_rho", "xi_rho")
    variables = {
        "zeta": (("time", "eta_rho", "xi_rho"), np.full((1, 4, 3), 0.2)),
        "temp": (t, np.full((1, 2, 4, 3), 5.0) + np.arange(3)),
        "salt": (t, np.full((1, 2, 4, 3), 32.0)),
        "u": (("time", "s_rho", "eta_rho", "xi_u"), u),
        "v": (("time", "s_rho", "eta_v", "xi_rho"), v),
        "ubar": (("time", "eta_rho", "xi_u"), np.full((1, 4, 2), UBAR)),
        "vbar": (("time", "eta_v", "xi_rho"), np.full((1, 3, 3), UBAR)),
    }
    _write(path, dims, variables | SIGMA, attrs)


def _edge_vars(edge: str, n_rho: int, n_u: int, n_v: int) -> dict:
    """Boundary variables of one edge, 2 records; along-edge sizes at rho/u/v points."""
    along = {"rho": ("eta_rho" if edge in ("west", "east") else "xi_rho")}
    along["u"] = "eta_rho" if edge in ("west", "east") else "xi_u"
    along["v"] = "eta_v" if edge in ("west", "east") else "xi_rho"

    def series(a):  # same values both records
        return np.stack([a, a])

    def bar(n):
        return series(np.linspace(0.5, 0.2, n))

    s, b = ("bry_time", "s_rho"), ("bry_time",)
    return {
        f"zeta_{edge}": (b + (along["rho"],), series(np.full(n_rho, 0.2))),
        f"temp_{edge}": (s + (along["rho"],), series(_column(n_rho, 6.0, 4.0))),
        f"salt_{edge}": (s + (along["rho"],), series(_column(n_rho, 32.0, 33.0))),
        f"u_{edge}": (s + (along["u"],), series(_column(n_u))),
        f"v_{edge}": (s + (along["v"],), series(_column(n_v))),
        f"ubar_{edge}": (b + (along["u"],), bar(n_u)),
        f"vbar_{edge}": (b + (along["v"],), bar(n_v)),
    }


def _bry_file(path: Path) -> None:
    dims = {"bry_time": 2, "s_rho": 2, "s_w": 3, "one": 1}
    dims |= {"eta_rho": 4, "xi_rho": 3, "eta_v": 3, "xi_u": 2}
    variables = {
        "bry_time": (
            ("bry_time",),
            [44649.0, 44650.0],
            {"units": "days since 1900-01-01 00:00:00"},
        )
    }
    variables |= _edge_vars("west", 4, 4, 3) | _edge_vars("east", 4, 4, 3)
    variables |= _edge_vars("south", 3, 2, 3)
    _write(path, dims, variables | SIGMA, NEW)


def _plant(path: Path, name: str, index, value: float) -> None:
    with netCDF4.Dataset(path, "a") as d:
        a = d[name][:]
        a[index] = value
        d[name][:] = a


def _read(path: Path, name: str) -> np.ndarray:
    with netCDF4.Dataset(path) as d:
        d.set_auto_mask(False)
        return np.asarray(d[name][:])


def _attrs(path: Path) -> list[str]:
    with netCDF4.Dataset(path) as d:
        return d.ncattrs()


# --- fixtures ----------------------------------------------------------------


@pytest.fixture
def case(tmp_path):
    """Sim folder with ibc.ini + grid, and templates of pytools' output."""
    sim = tmp_path / "sim"
    sim.mkdir()
    _grid(sim / "croco_grd.nc")
    templates = tmp_path / "templates"
    templates.mkdir()
    _ini_file(templates / INI_NAME)
    _bry_file(templates / BRY_NAME)

    def write_ini(uv_conserv: int = 1, freq: str = "1D") -> Path:
        path = sim / "ibc.ini"
        path.write_text(IBC_INI.format(files_dir=sim, uv_conserv=uv_conserv, freq=freq))
        return path

    write_ini()
    return {
        "sim": sim,
        "ini": sim / "ibc.ini",
        "templates": templates,
        "write_ini": write_ini,
    }


def _copy_body(src: Path) -> str:
    return f"shutil.copyfile({str(src)!r}, os.path.join(out, {src.name!r}))"


def _touch_or_copy_body(src: Path) -> str:
    """Rewrite nothing if the output exists (only its mtime), so reruns see the same file."""
    dst = f"os.path.join(out, {src.name!r})"
    return f"os.utime({dst}) if os.path.exists({dst}) else {_copy_body(src)}"


@pytest.fixture
def fake_pytools(tmp_path, monkeypatch, case):
    """install(ini_body, bry_body): fake $PYTOOLS_DIR/prepro scripts; default: copy templates."""
    pytools = tmp_path / "pytools"
    (pytools / "prepro" / "Modules").mkdir(parents=True)
    monkeypatch.setenv("PYTOOLS_DIR", str(pytools))

    def install(ini_body: str | None = None, bry_body: str | None = None) -> Path:
        t = case["templates"]
        bodies = {
            "make_ini.py": ini_body or _copy_body(t / INI_NAME),
            "make_bry.py": bry_body or _copy_body(t / BRY_NAME),
        }
        for script, body in bodies.items():
            (pytools / "prepro" / script).write_text(FAKE.format(body=body))
        return pytools

    install()
    return install


# --- Step 1: failures before pytools -----------------------------------------


def test_refuses_missing_ibc_ini(tmp_path, fake_pytools):
    with pytest.raises(FileNotFoundError, match="ibc.ini"):
        make_ibc(tmp_path / "nope" / "ibc.ini")


def test_refuses_missing_grid(case, fake_pytools):
    (case["sim"] / "croco_grd.nc").unlink()
    with pytest.raises(FileNotFoundError, match="croco_grd.nc"):
        make_ibc(case["ini"])
    assert not (case["sim"] / "make_ini.log").exists()


def test_refuses_unset_pytools_dir(case, monkeypatch):
    monkeypatch.delenv("PYTOOLS_DIR", raising=False)
    with pytest.raises(RuntimeError, match="PYTOOLS_DIR"):
        make_ibc(case["ini"])


# --- Steps 2-4: running pytools, finding output ------------------------------


def test_runs_pytools_and_returns_files(case, fake_pytools):
    made = make_ibc(case["ini"])
    assert made == {"ini": case["sim"] / INI_NAME, "bry": case["sim"] / BRY_NAME}
    for script in ("make_ini", "make_bry"):
        assert "fake pytools ran" in (case["sim"] / f"{script}.log").read_text()


def test_no_bry_runs_only_make_ini(case, fake_pytools):
    made = make_ibc(case["ini"], bry=False)
    assert list(made) == ["ini"]
    assert not (case["sim"] / "make_bry.log").exists()
    assert not (case["sim"] / BRY_NAME).exists()


def test_fails_on_nonzero_exit(case, fake_pytools):
    fake_pytools(ini_body="sys.exit(3)")
    with pytest.raises(RuntimeError, match=r"make_ini.py failed \(exit 3\)"):
        make_ibc(case["ini"])


@pytest.mark.parametrize("text", ["ERROR: no data for 2022-04-01", "Traceback (most"])
def test_fails_on_error_in_log_with_exit_0(case, fake_pytools, text):
    t = case["templates"]
    fake_pytools(bry_body=f"{_copy_body(t / BRY_NAME)}; print({text!r})")
    with pytest.raises(RuntimeError, match=r"make_bry.py failed \(exit 0\)"):
        make_ibc(case["ini"])
    assert text in (case["sim"] / "make_bry.log").read_text()


def test_fails_on_missing_output(case, fake_pytools):
    fake_pytools(ini_body="pass")
    with pytest.raises(RuntimeError, match="croco_ini.*none"):
        make_ibc(case["ini"])


def test_fails_on_old_output_only(case, fake_pytools):
    """A croco_ini*.nc from before the run is not pytools' output."""
    old = case["sim"] / INI_NAME
    shutil.copyfile(case["templates"] / INI_NAME, old)
    os.utime(old, (1e9, 1e9))
    fake_pytools(ini_body="pass")
    with pytest.raises(RuntimeError, match="none"):
        make_ibc(case["ini"])


def test_fails_on_two_outputs(case, fake_pytools):
    t = case["templates"]
    second = "shutil.copyfile(os.path.join(out, 'croco_ini_mercator_Y2022M04.nc'), "
    second += "os.path.join(out, 'croco_ini_other.nc'))"
    fake_pytools(ini_body=f"{_copy_body(t / INI_NAME)}; {second}")
    with pytest.raises(RuntimeError, match="croco_ini_mercator.*croco_ini_other"):
        make_ibc(case["ini"])


def test_ignores_older_file_next_to_output(case, fake_pytools):
    old = case["sim"] / "croco_ini_old.nc"
    shutil.copyfile(case["templates"] / INI_NAME, old)
    os.utime(old, (1e9, 1e9))
    assert make_ibc(case["ini"])["ini"] == case["sim"] / INI_NAME


# --- Step 5: time shift ------------------------------------------------------


def test_daily_bry_time_shifted_half_day(case, fake_pytools):
    bry = make_ibc(case["ini"])["bry"]
    assert _read(bry, "bry_time").tolist() == [44649.5, 44650.5]
    with netCDF4.Dataset(bry) as d:
        assert d.getncattr("alligator_bry_time_shift_days") == 0.5


def test_bry_time_shifted_only_once(case, fake_pytools):
    t = case["templates"]
    fake_pytools(bry_body=_touch_or_copy_body(t / BRY_NAME))
    make_ibc(case["ini"])
    bry = make_ibc(case["ini"])["bry"]  # same file, post-processed again
    assert _read(bry, "bry_time").tolist() == [44649.5, 44650.5]


def test_hourly_bry_time_not_shifted(case, fake_pytools):
    case["write_ini"](freq="1h")
    bry = make_ibc(case["ini"])["bry"]
    assert _read(bry, "bry_time").tolist() == [44649.0, 44650.0]
    assert "alligator_bry_time_shift_days" not in _attrs(bry)


# --- Step 6: depth-mean fix --------------------------------------------------


def _expected_u(mean: float, bar: float) -> list[float]:
    """[bottom, top] after u <- u - <u> + ubar, for u = [1, 3]."""
    return [1 - mean + bar, 3 - mean + bar]


def test_fix_on_hand_built_columns_initial(case, fake_pytools):
    ini_file = make_ibc(case["ini"])["ini"]
    u = _read(ini_file, "u")[0]  # (s, eta_rho, xi_u)
    for row, mean in enumerate(MEAN_BY_ROW):
        for i in range(2):
            got = u[:, row, i]
            assert got == pytest.approx(_expected_u(mean, UBAR), abs=1e-12)  # float64
    # v-point between rho rows 2 (h = 2) and 3 (h = 200), xi 0: h = 101
    v = _read(ini_file, "v")[0]
    mean_101 = 1 + 2 * 35.3 / 111  # 5 + 30.3, 10 + 101
    assert v[:, 2, 0] == pytest.approx(_expected_u(mean_101, UBAR), abs=1e-12)
    with netCDF4.Dataset(ini_file) as d:
        assert d.getncattr("alligator_uv_depth_mean_fix") == 1


def test_fix_on_hand_built_columns_boundary(case, fake_pytools):
    bry_file = make_ibc(case["ini"])["bry"]
    u_west = _read(
        bry_file, "u_west"
    )  # (time, s, eta_rho); h at west u-points = H[:, 0]
    for row, mean in enumerate(MEAN_BY_ROW):
        bar = EDGE_BAR[row]  # ubar_west = linspace(0.5, 0.2, 4)
        assert u_west[1, :, row] == pytest.approx(_expected_u(mean, bar), abs=1e-12)
    # south u-points lie on row 0 (h = 0.001); ubar_south = linspace(0.5, 0.2, 2)
    u_south = _read(bry_file, "u_south")
    assert u_south[0, :, 1] == pytest.approx(
        _expected_u(MEAN_BY_ROW[0], 0.2), abs=1e-12
    )
    assert "alligator_uv_depth_mean_fix" in _attrs(bry_file)


def test_fix_is_idempotent(case, fake_pytools):
    t = case["templates"]
    fake_pytools(
        ini_body=_touch_or_copy_body(t / INI_NAME),
        bry_body=_touch_or_copy_body(t / BRY_NAME),
    )
    first = make_ibc(case["ini"])
    before = {
        k: (_read(p, "u") if k == "ini" else _read(p, "u_west"))
        for k, p in first.items()
    }
    second = make_ibc(case["ini"])
    np.testing.assert_array_equal(_read(second["ini"], "u"), before["ini"])
    np.testing.assert_array_equal(_read(second["bry"], "u_west"), before["bry"])


def test_no_fix_without_uv_conserv(case, fake_pytools):
    case["write_ini"](uv_conserv=0)
    ini_file = make_ibc(case["ini"])["ini"]
    assert (_read(ini_file, "u")[0, :, 0, 0] == [1.0, 3.0]).all()
    assert "alligator_uv_depth_mean_fix" not in _attrs(ini_file)


def test_fix_refuses_old_s_coord(case, fake_pytools):
    _ini_file(case["templates"] / INI_NAME, attrs={"VertCoordType": "OLD"})
    with pytest.raises(ValueError, match="NEW_S_COORD"):
        make_ibc(case["ini"])


# --- Step 7: checks ----------------------------------------------------------


@pytest.mark.parametrize(
    ("template", "name", "index", "value"),
    [
        (INI_NAME, "temp", (0, 1, 2, 1), np.nan),
        (INI_NAME, "zeta", (0, 3, 0), 1e37),
        (INI_NAME, "vbar", (0, 1, 1), np.nan),
        (BRY_NAME, "salt_west", (1, 0, 2), np.nan),
        (BRY_NAME, "zeta_south", (0, 1), 9.96921e36),
    ],
)
def test_checks_catch_planted_nan_or_fill(
    case, fake_pytools, template, name, index, value
):
    _plant(case["templates"] / template, name, index, value)
    with pytest.raises(ValueError, match=rf"checks failed:[\s\S]*{name}: 1 wet values"):
        make_ibc(case["ini"])


def test_checks_ignore_nan_on_land(case, fake_pytools):
    wet = np.ones_like(H)
    wet[3, 2] = 0  # land in the north-east corner, also on the east edge
    _grid(case["sim"] / "croco_grd.nc", wet)
    _plant(case["templates"] / INI_NAME, "temp", (0, 0, 3, 2), np.nan)
    _plant(case["templates"] / BRY_NAME, "temp_east", (0, 0, 3), np.nan)
    make_ibc(case["ini"])


def test_checks_catch_constant_boundary_velocity(case, fake_pytools):
    with netCDF4.Dataset(case["templates"] / BRY_NAME, "a") as d:
        d["vbar_east"][:] = 0.1
    with pytest.raises(ValueError, match="vbar_east: all NaN/fill or constant"):
        make_ibc(case["ini"])


def test_checks_catch_all_nan_boundary_velocity(case, fake_pytools):
    with netCDF4.Dataset(case["templates"] / BRY_NAME, "a") as d:
        d["ubar_south"][:] = np.nan
    with pytest.raises(ValueError, match="ubar_south: all NaN/fill or constant"):
        make_ibc(case["ini"])


def test_checks_catch_speed_over_3_after_fix_initial(case, fake_pytools):
    # u = [-5, 5]: the fix keeps the shear of 10 m/s, so one level stays above 3 m/s
    _plant(case["templates"] / INI_NAME, "u", (0, 0, 3, 1), -5.0)
    _plant(case["templates"] / INI_NAME, "u", (0, 1, 3, 1), 5.0)
    with pytest.raises(ValueError, match=r"ini_mercator_Y2022M04.nc u: 1 values"):
        make_ibc(case["ini"])


def test_checks_catch_speed_over_3_boundary(case, fake_pytools):
    # column [1, 9] at h = (0.001 - 0.02) / 2: <v> = 1 + 8 * 4.99715 / 9.9905 = 5.0015,
    # vbar 0.5 -> [-3.5015, 4.4985]: both levels above 3 m/s
    _plant(case["templates"] / BRY_NAME, "v_east", (1, 1, 0), 9.0)
    with pytest.raises(ValueError, match=r"v_east: 2 values with \|value\| > 3"):
        make_ibc(case["ini"])


def test_no_new_problem_after_large_pytools_error_is_fixed(case, fake_pytools):
    """pytools' blow-up: depth-uniform 27.4 m/s on a near-dry cell, ubar small; fixed, passes."""
    _plant(case["templates"] / INI_NAME, "u", (0, slice(None), 0, 0), 27.4)
    u = _read(make_ibc(case["ini"])["ini"], "u")
    assert u[0, :, 0, 0] == pytest.approx(
        [UBAR, UBAR], abs=1e-12
    )  # uniform -> <u> = 27.4


# --- CLI ---------------------------------------------------------------------


def _cli(*args: str, pytools: Path) -> subprocess.CompletedProcess:
    env = os.environ | {"PYTOOLS_DIR": str(pytools)}
    return subprocess.run(
        [CLI, *args], check=False, capture_output=True, text=True, env=env
    )


def test_cli_success(case, fake_pytools):
    r = _cli(str(case["ini"]), pytools=fake_pytools())
    assert r.returncode == 0, r.stderr
    assert "make_ini.py: ok" in r.stdout
    assert "max |change|" in r.stdout
    assert f"bry: {case['sim'] / BRY_NAME}" in r.stdout


def test_cli_no_ini(case, fake_pytools):
    r = _cli(str(case["ini"]), "--no-ini", pytools=fake_pytools())
    assert r.returncode == 0, r.stderr
    assert "make_ini.py" not in r.stdout
    assert not (case["sim"] / INI_NAME).exists()


def test_cli_failure(case, fake_pytools):
    r = _cli(str(case["ini"]), pytools=fake_pytools(ini_body="sys.exit(1)"))
    assert r.returncode != 0
    assert "error: make_ini.py failed" in r.stderr


# --- slow: real pytools on gulf_2km_apr --------------------------------------

REF = Path(__file__).resolve().parents[2] / "sims" / "gulf_2km_apr" / "02_currents"


@pytest.mark.slow
def test_gulf_2km_apr_matches_reference(tmp_path, monkeypatch):
    """Reference: sims/gulf_2km_apr/02_currents/make_inputs.out (3 decimals printed)."""
    text = (REF / "ibc.ini").read_text()
    old = "croco_files_dir = /workspaces/croco_pod/sims/gulf_2km_apr/02_currents/"
    assert old in text
    (tmp_path / "ibc.ini").write_text(
        text.replace(old, f"croco_files_dir = {tmp_path}/")
    )
    shutil.copyfile(REF / "croco_grd.nc", tmp_path / "croco_grd.nc")

    before = {}
    real_fix = ibc._fix_depth_mean

    def spy(path, targets):
        for name, *_ in targets:
            before[(path.name[:9], name)] = _read(path, name).astype(float)
        real_fix(path, targets)

    monkeypatch.setattr(ibc, "_fix_depth_mean", spy)
    made = make_ibc(tmp_path / "ibc.ini")

    u, v = _read(made["ini"], "u"), _read(made["ini"], "v")
    # make_inputs.out: max |u| 27.405 -> 0.758, max |v| 16.133 -> 0.832; 3 decimals printed
    assert np.abs(before[("croco_ini", "u")]).max() == pytest.approx(27.405, abs=6e-4)
    assert np.abs(before[("croco_ini", "v")]).max() == pytest.approx(16.133, abs=6e-4)
    assert np.abs(u).max() == pytest.approx(0.758, abs=6e-4)
    assert np.abs(v).max() == pytest.approx(0.832, abs=6e-4)
    # boundary: max |change| <= 0.014 m/s (u_east), printed to 3 decimals
    edges = [k for k in before if k[0] == "croco_bry"]
    assert sorted(n for _, n in edges) == sorted(
        f"{c}_{e}" for c in "uv" for e in ("south", "west", "east")
    )
    change = max(np.abs(_read(made["bry"], k[1]) - before[k]).max() for k in edges)
    assert change == pytest.approx(0.014, abs=6e-4)
    # bry_time: 33 records, 44649.5 to 44681.5 days since 1900
    t = _read(made["bry"], "bry_time")
    assert (len(t), t[0], t[-1]) == (33, 44649.5, 44681.5)
