"""Tests for alligator.hrrr_ak (design: alligator/design/hrrr_ak.md).

No test reaches the HRRR bucket: an autouse fixture makes every real HTTPS connection fail, and the
download tests use FakeFetcher, which serves small synthetic GRIB2 messages (written with ecCodes) and
their .idx files.
"""

import datetime
import http.client
import sys

import eccodes
import netCDF4
import numpy as np
import pytest
from pyproj import Proj

from alligator import hrrr_ak as ha
from alligator.cli import hrrr_ak as cli

LOV, LAD, R = 225.0, 60.0, 6371229.0
PROJ = Proj(proj="stere", lat_0=90, lat_ts=LAD, lon_0=LOV, R=R)
NX, NY, DX = 40, 40, 10000.0  # synthetic HRRR-like grid, 10 km
X0, Y0 = PROJ(-135.0, 58.0)  # grid centred near 58N 135W
X0, Y0 = X0 - NX / 2 * DX, Y0 - NY / 2 * DX
LON1, LAT1 = PROJ(X0, Y0, inverse=True)
CONST = {  # field key -> constant value in the synthetic files
    "tmp": 283.15, "rh": 80.0, "dswrf": 500.0, "uswrf": 50.0, "dlwrf": 300.0, "ulwrf": 380.0,
    "apcp": 1.0, "ugrd": 3.0, "vgrd": 4.0, "mslma": 101000.0, "land": 0.0,
}  # fmt: skip


@pytest.fixture(autouse=True)
def no_network(monkeypatch):
    """Any test that would open a real connection fails instead."""

    def refuse(*args, **kwargs):
        raise AssertionError("test tried to open a real HTTPS connection")

    monkeypatch.setattr(http.client, "HTTPSConnection", refuse)


def grib(values: np.ndarray) -> bytes:
    """One GRIB2 message on the synthetic polar stereographic grid, values (NY, NX), south row first."""
    h = eccodes.codes_grib_new_from_samples("GRIB2")
    eccodes.codes_set(h, "gridDefinitionTemplateNumber", 20)
    for key, val in (
        ("Nx", NX), ("Ny", NY), ("latitudeOfFirstGridPointInDegrees", LAT1),
        ("longitudeOfFirstGridPointInDegrees", LON1 % 360), ("LaDInDegrees", LAD),
        ("orientationOfTheGridInDegrees", LOV), ("DxInMetres", DX), ("DyInMetres", DX),
        ("shapeOfTheEarth", 6), ("resolutionAndComponentFlags", 8), ("scanningMode", 64),
    ):  # fmt: skip
        eccodes.codes_set(h, key, val)
    eccodes.codes_set_values(h, np.asarray(values, float).ravel())
    msg = eccodes.codes_get_message(h)
    eccodes.codes_release(h)
    return msg


def hrrr_file(run: datetime.datetime, k: int, values=None, drop=()):
    """(grib bytes, idx text) of a wrfsfcf0k file holding every field (except `drop`) + a filler."""
    values = values or {}
    body, lines = b"", []
    entries = [(key, *ha.FIELDS[key]) for key in ha.FIELDS if key not in drop]
    entries.append(
        ("ice", "ICEC", "surface", "{k} hour fcst")
    )  # a field after the wanted ones
    for n, (key, var, level, label) in enumerate(entries, start=1):
        field = values.get(key, np.full((NY, NX), CONST.get(key, 0.0)))
        lines.append(
            f"{n}:{len(body)}:d={run:%Y%m%d%H}:{var}:{level}:{label.format(k=k, km1=k - 1)}:"
        )
        body += grib(field)
    return body, "\n".join(lines) + "\n"


class FakeFetcher:
    """Serves synthetic files by remote path and byte range; counts calls."""

    def __init__(self):
        self.files: dict[str, bytes] = {}
        self.calls = 0
        self.closed = False

    def add(self, run, k, **kw):
        body, idx = hrrr_file(run, k, **kw)
        remote = ha._remote(run, k)
        self.files[remote], self.files[remote + ".idx"] = body, idx.encode()

    def add_hours(self, hours, **kw):
        for t in hours:
            self.add(*ha._source(t), **kw)

    def get(self, path, first=None, last=None):
        self.calls += 1
        data = self.files[path]
        return (
            data
            if first is None
            else data[first : (None if last is None else last + 1)]
        )

    def close(self):
        self.closed = True


def grid_file(tmp_path, angle_deg=0.0):
    path = tmp_path / "grd.nc"
    lon, lat = np.meshgrid(np.linspace(-136.0, -134.0, 5), np.linspace(57.5, 58.5, 4))
    with netCDF4.Dataset(path, "w") as g:
        g.createDimension("eta_rho", 4)
        g.createDimension("xi_rho", 5)
        for name, val in (
            ("lon_rho", lon),
            ("lat_rho", lat),
            ("angle", np.deg2rad(angle_deg) + 0 * lon),
        ):
            g.createVariable(name, "f8", ("eta_rho", "xi_rho"))[:] = val
    return path


def hour(text):
    return datetime.datetime.fromisoformat(text)


# --- run and lead ---------------------------------------------------------------


@pytest.mark.parametrize(
    "valid, run, k",
    [
        ("2022-08-01T00", "2022-07-31T21", 3),
        ("2022-08-01T01", "2022-08-01T00", 1),
        ("2022-08-01T02", "2022-08-01T00", 2),
        ("2022-08-01T03", "2022-08-01T00", 3),
        ("2022-08-01T04", "2022-08-01T03", 1),
    ],
)
def test_source_newest_run_lead_1_to_3(valid, run, k):
    assert ha._source(hour(valid)) == (hour(run), k)


def test_hours_inclusive_and_checked():
    assert len(ha._hours("2022-08-01", "2022-08-02")) == 25
    with pytest.raises(ValueError):
        ha._hours("2022-08-02", "2022-08-01")
    with pytest.raises(ValueError):
        ha._hours("2022-08-01T00:30", "2022-08-02")


# --- index ------------------------------------------------------------------------


def test_parse_idx_ranges():
    body, idx = hrrr_file(hour("2022-08-01T00"), 2)
    ranges = ha._parse_idx(idx, 2)
    assert set(ranges) == set(ha.FIELDS)
    first, last = ranges["tmp"]
    assert body[first : first + 4] == b"GRIB" and body[last - 3 : last + 1] == b"7777"


def test_parse_idx_last_line_open_ended():
    rows = [f"{n}:{n * 10}:d=2022080100:{v}:{lvl}:{lab.format(k=1, km1=0)}:" for n, (v, lvl, lab) in enumerate(ha.FIELDS.values())]  # fmt: skip
    ranges = ha._parse_idx("\n".join(rows), 1)
    assert ranges["land"][1] is None  # LAND is the last line here


def test_parse_idx_missing_field():
    _, idx = hrrr_file(hour("2022-08-01T00"), 1, drop=("apcp",))
    with pytest.raises(ha.HrrrError, match="APCP"):
        ha._parse_idx(idx, 1)


def test_parse_idx_wrong_lead_label():
    _, idx = hrrr_file(hour("2022-08-01T00"), 1)
    with pytest.raises(ha.HrrrError):
        ha._parse_idx(idx, 2)


def test_parse_idx_duplicate():
    _, idx = hrrr_file(hour("2022-08-01T00"), 1)
    line = next(x for x in idx.splitlines() if ":TMP:" in x)
    with pytest.raises(ha.HrrrError, match="2 times"):
        ha._parse_idx(idx + line.replace("1:", "99:", 1) + "\n", 1)


# --- download and cache -------------------------------------------------------------


def test_fetch_hour_caches(tmp_path):
    f = FakeFetcher()
    t = hour("2022-08-01T01")
    f.add(*ha._source(t))
    paths = ha._fetch_hour(f, tmp_path, t)
    assert set(paths) == set(ha.FIELDS) and all(p.exists() for p in paths.values())
    calls = f.calls
    ha._fetch_hour(f, tmp_path, t)
    assert f.calls == calls  # nothing downloaded again


def test_fetch_hour_wrong_length(tmp_path):
    f = FakeFetcher()
    t = hour("2022-08-01T01")
    f.add(*ha._source(t))
    real = f.get
    f.get = lambda p, a=None, b=None: (
        real(p, a, b)[:-10] if a is not None else real(p, a, b)
    )
    with pytest.raises(ha.HrrrError, match="bytes"):
        ha._fetch_hour(f, tmp_path, t)
    assert not list(tmp_path.rglob("*.grib2"))  # no field written (only .idx)


def test_fetch_hour_not_grib(tmp_path):
    f = FakeFetcher()
    t = hour("2022-08-01T01")
    f.add(*ha._source(t))
    real = f.get
    f.get = lambda p, a=None, b=None: (
        b"XXXX" + real(p, a, b)[4:] if a is not None else real(p, a, b)
    )
    with pytest.raises(ha.HrrrError, match="GRIB"):
        ha._fetch_hour(f, tmp_path, t)
    assert not list(tmp_path.rglob("*.grib2"))


# --- conversions, rotation, fill, interpolation ---------------------------------------


def test_convert_units_by_hand():
    one = np.ones(1)
    f = {k: CONST[k] * one for k in CONST if k != "land"}
    out = ha._convert(f)
    assert out["tair"][0] == pytest.approx(10.0)  # 283.15 K
    assert out["rhum"][0] == pytest.approx(0.8)
    assert out["radsw"][0] == pytest.approx(450.0)
    assert out["radlw"][0] == pytest.approx(80.0)  # net longwave, positive upward
    assert out["radlw_in"][0] == pytest.approx(300.0)
    assert out["prate"][0] == pytest.approx(2.4)  # 1 mm in 1 h = 24 mm/day = 2.4 cm/day
    assert out["patm"][0] == pytest.approx(101000.0)


def east_north_in_grid(lon, lat, d=1e-4):
    """Unit vectors of east and north in HRRR grid x/y, by finite differences of the projection
    (truncation error ~2e-6 for d = 1e-4 deg)."""
    x, y = PROJ(lon, lat)
    xe, ye = PROJ(lon + d, lat)
    xn, yn = PROJ(lon, lat + d)
    e, n = np.array([xe - x, ye - y]), np.array([xn - x, yn - y])
    return e / np.linalg.norm(e), n / np.linalg.norm(n)


@pytest.mark.parametrize("lon", [-135.0, 180.0, -150.0, -120.0])
def test_rotate_to_earth_matches_projection(lon):
    e, n = east_north_in_grid(lon, 58.0)
    for ug, vg in ((1.0, 0.0), (0.0, 1.0), (3.0, -2.0)):
        ue, vn = ha._rotate_to_earth(ug, vg, lon, LOV)
        assert ue == pytest.approx(ug * e[0] + vg * e[1], abs=1e-5)
        assert vn == pytest.approx(ug * n[0] + vg * n[1], abs=1e-5)


def test_rotate_to_earth_by_hand():
    assert ha._rotate_to_earth(1.0, 0.0, -135.0, LOV) == pytest.approx((1.0, 0.0))
    assert ha._rotate_to_earth(1.0, 0.0, 180.0, LOV) == pytest.approx(
        (0.5**0.5, 0.5**0.5)
    )


def test_rotate_to_grid_and_back():
    a = np.deg2rad(30.0)
    xi, eta = ha._rotate_to_grid(1.0, 0.0, a)
    assert (xi, eta) == pytest.approx((np.cos(a), -np.sin(a)))
    assert ha._rotate_to_grid(xi, eta, -a) == pytest.approx((1.0, 0.0))


def test_fill_land_nearest_sea():
    field = np.array([[1.0, 2.0, 99.0], [4.0, 5.0, 99.0]])
    land = np.array([[0.0, 0.0, 1.0], [0.0, 0.0, 1.0]])
    assert ha._fill_land(field, land).tolist() == [[1.0, 2.0, 2.0], [4.0, 5.0, 5.0]]
    with pytest.raises(ha.HrrrError):
        ha._fill_land(field, np.ones_like(land))


def test_interpolation_linear_field_exact(tmp_path):
    lon, lat, _ = ha._read_grid(grid_file(tmp_path))
    _, geo = ha._read(write(tmp_path / "f.grib2", grib(np.zeros((NY, NX)))))
    h = ha._Hrrr(geo, lon, lat, margin=0.5)
    xx, yy = np.meshgrid(h.x, h.y)
    out = h.to_model(2e-5 * xx - 3e-5 * yy + 7.0)
    assert out == pytest.approx(2e-5 * h.mx - 3e-5 * h.my + 7.0, rel=1e-9)


def test_grid_outside_domain(tmp_path):
    lon, lat, _ = ha._read_grid(grid_file(tmp_path))
    _, geo = ha._read(write(tmp_path / "f.grib2", grib(np.zeros((NY, NX)))))
    with pytest.raises(ha.HrrrError, match="domain"):
        ha._Hrrr(geo, lon, lat, margin=5.0)


def write(path, data):
    path.write_bytes(data)
    return path


# --- build -------------------------------------------------------------------------


def test_build_end_to_end(tmp_path):
    f = FakeFetcher()
    hours = ha._hours("2022-08-01T00", "2022-08-01T04")
    f.add_hours(hours)
    out = ha.build(tmp_path / "blk.nc", grid=grid_file(tmp_path), start="2022-08-01T00",
                   end="2022-08-01T04", margin=0.5, cache=tmp_path / "cache", fetcher=f)  # fmt: skip
    assert f.closed
    with netCDF4.Dataset(out) as nc:
        assert set(ha.OUT_VARS) <= set(nc.variables)
        assert nc["bulk_time"].units == "days since 1900-01-01 00:00:00"
        assert nc["bulk_time"][0] == pytest.approx(
            44772.0
        )  # 2022-08-01 in days since 1900
        assert nc["bulk_time"][-1] - nc["bulk_time"][0] == pytest.approx(4 / 24)
        assert np.asarray(nc["tair"][:]) == pytest.approx(10.0)
        assert np.asarray(nc["prate"][:]) == pytest.approx(2.4)
        assert nc["prate"].units == "centimeter day-1"
        # wind: constant grid-relative (3, 4); speed kept, direction per point = rotation
        speed = np.hypot(np.asarray(nc["uwnd"][:]), np.asarray(nc["vwnd"][:]))
        assert speed == pytest.approx(5.0, rel=1e-5)
    assert (tmp_path / "blk.nc.sources.md").read_text().count("wrfsfcf0") == len(hours)


def test_build_angle_rotates_winds(tmp_path):
    f = FakeFetcher()
    f.add_hours(ha._hours("2022-08-01T01", "2022-08-01T01"))
    kw = {
        "start": "2022-08-01T01",
        "end": "2022-08-01T01",
        "margin": 0.5,
        "cache": tmp_path / "c",
        "fetcher": f,
    }
    a = ha.build(tmp_path / "a.nc", grid=grid_file(tmp_path / "", 0.0), **kw)
    g30 = tmp_path / "g30"
    g30.mkdir()
    b = ha.build(tmp_path / "b.nc", grid=grid_file(g30, 30.0), **kw)
    with netCDF4.Dataset(a) as na, netCDF4.Dataset(b) as nb:
        ue, vn = np.asarray(na["uwnd"][0]), np.asarray(na["vwnd"][0])
        c, s = np.cos(np.deg2rad(30)), np.sin(np.deg2rad(30))
        assert np.asarray(nb["uwnd"][0]) == pytest.approx(ue * c + vn * s, rel=1e-5)
        assert np.asarray(nb["vwnd"][0]) == pytest.approx(-ue * s + vn * c, rel=1e-5)


def test_build_missing_field_writes_nothing(tmp_path):
    f = FakeFetcher()
    hours = ha._hours("2022-08-01T01", "2022-08-01T02")
    f.add(*ha._source(hours[0]))
    f.add(*ha._source(hours[1]), drop=("ugrd",))
    with pytest.raises(ha.HrrrError, match="UGRD"):
        ha.build(tmp_path / "blk.nc", grid=grid_file(tmp_path), start="2022-08-01T01",
                 end="2022-08-01T02", margin=0.5, cache=tmp_path / "cache", fetcher=f)  # fmt: skip
    assert not (tmp_path / "blk.nc").exists()
    assert not list(tmp_path.glob(".blk.nc*"))


def test_build_refuses_existing_out(tmp_path):
    (tmp_path / "blk.nc").write_text("x")
    with pytest.raises(FileExistsError):
        ha.build(
            tmp_path / "blk.nc",
            grid=grid_file(tmp_path),
            start="2022-08-01",
            end="2022-08-01",
        )


def test_cli_error_exit_code(tmp_path, monkeypatch, capsys):
    (tmp_path / "blk.nc").write_text("x")
    argv = ["croco-hrrr-ak", str(tmp_path / "blk.nc"), "--grid", str(grid_file(tmp_path)),
            "--start", "2022-08-01", "--end", "2022-08-01"]  # fmt: skip
    monkeypatch.setattr(sys, "argv", argv)
    assert cli.main() == 1
    assert "error" in capsys.readouterr().err
