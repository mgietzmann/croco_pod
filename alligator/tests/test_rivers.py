"""Tests for alligator.rivers (design: alligator/design/rivers.md).

The tool reads local files only; an autouse guard makes any socket connection fail anyway.

Synthetic world (expected values below are worked out by hand from it):
- GloFAS 0.05 deg grid, rows r = 0..10 at lat 60.475 - 0.05 r (descending), cols c = 0..13 at
  lon -150.225 + 0.05 c. Model grid 6 x 8 on the same 0.05 deg spacing: model cell (j, i) is
  GloFAS pixel (8 - j, i + 2). Model box: lat 60.075..60.325, lon -150.125..-149.775.
- Model water (j up, i right): the west part, open only on the west edge.
- Rivers (GloFAS pixels, upstream -> end; every pixel adds 20 km2 of drainage, B's 23 km2):
  A: row 5, cols 13 -> 5, end (5, 5) = model (3, 3), 100 m3/s; tributary T: (2,7) (3,7) (4,7)
     -> joins A at (5, 7); A's end drains 12 pixels = 240 km2.
  B: row 7, cols 11 -> 7, end (7, 7) = model (1, 5), inland of the coast, 30 m3/s, 115 km2.
  C: row 1, cols 6 -> 3, end (1, 3) at lat 60.425, outside the box (another sea), 50 m3/s.
  D: single pixel (4, 8) = model (4, 6), 0.5 m3/s (below 1 m3/s).
  E: single pixel (4, 5) = model (4, 3), 5 m3/s.
  In the box with >= 1 m3/s: A, B, E = 135 m3/s; share 0.9 -> 121.5 -> A + B (130) kept.
"""

import csv
import datetime
import itertools
import json
import socket
import sys
from pathlib import Path
from types import SimpleNamespace

import netCDF4
import numpy as np
import pytest

from alligator import rivers as rv
from alligator.cli import rivers as cli

GLAT = 60.475 - 0.05 * np.arange(11)
GLON = -150.225 + 0.05 * np.arange(14)
MLAT = 60.075 + 0.05 * np.arange(6)
MLON = -150.125 + 0.05 * np.arange(8)
MASK = np.array(
    [
        [0, 0, 0, 0, 0, 0, 0, 0],  # j = 0 (south)
        [1, 1, 0, 0, 0, 0, 0, 0],
        [1, 1, 1, 0, 0, 0, 0, 0],
        [1, 1, 1, 0, 0, 0, 0, 0],
        [1, 1, 1, 0, 0, 0, 0, 0],
        [0, 0, 0, 0, 0, 0, 0, 0],  # j = 5 (north)
    ]
)
PATHS = {  # river: (GloFAS pixels upstream -> end, flow at the end m3/s)
    "A": ([(5, c) for c in range(13, 4, -1)], 100.0),
    "T": ([(2, 7), (3, 7), (4, 7), (5, 7)], 20.0),  # last pixel is A's: joins it
    "B": ([(7, c) for c in range(11, 6, -1)], 30.0),
    "C": ([(1, c) for c in range(6, 2, -1)], 50.0),
    "D": ([(4, 8)], 0.5),
    "E": ([(4, 5)], 5.0),
}
ID_A, ID_B, ID_E = "R60.225N149.975W", "R60.125N149.875W", "R60.275N149.975W"
CFS = 0.3048**3  # m3 per ft3 (1 ft = 0.3048 m exactly)
DAYS = [datetime.date(2022, 7, 27) + datetime.timedelta(days=k) for k in range(12)]
CROCO_FILES = (
    "croco_runoff.nc",
    "croco_in_psource.txt",
    "croco_grd_rivers.nc",
    "croco_ini_rivers.nc",
)
REVIEW_FILES = ("sources.csv", "sources.geojson", "map_sources.png", "map_temperature.png",
                "map_glacier.png", "flow_distribution.png", "SOURCES.md")  # fmt: skip


@pytest.fixture(autouse=True)
def no_network(monkeypatch):
    """Any test that would open a network connection fails instead."""

    def refuse(*args, **kwargs):
        raise AssertionError("test tried to open a network connection")

    monkeypatch.setattr(socket.socket, "connect", refuse)


# --- the synthetic world ------------------------------------------------------------------


def _ldd() -> np.ndarray:
    code = {v: k for k, v in rv.STEP.items()}
    ldd = np.full((len(GLAT), len(GLON)), np.nan)
    for name, (cells, _) in PATHS.items():
        for a, b in itertools.pairwise(cells):
            ldd[a] = code[(b[0] - a[0], b[1] - a[1])]
        if name != "T":
            ldd[cells[-1]] = 5
    return ldd


def _uparea(ldd: np.ndarray) -> np.ndarray:
    """20 km2 per pixel (B's 23 km2), accumulated down the drainage [m2]."""
    up = np.where(np.isfinite(ldd), 0.0, np.nan)
    b_cells = set(PATHS["B"][0])
    for r, c in np.argwhere(np.isfinite(ldd)):
        local = 23e6 if (r, c) in b_cells else 20e6
        while True:
            up[r, c] += local
            if int(ldd[r, c]) == 5:
                break
            dr, dc = rv.STEP[int(ldd[r, c])]
            r, c = r + dr, c + dc
    return up


def _discharge(spike: float | None) -> np.ndarray:
    """(time, lat, lon): each river's flow on its pixels; B gets `spike` on the record
    stamped 2022-08-02 00:00 (the mean of 08-01)."""
    q = np.full((len(DAYS), len(GLAT), len(GLON)), np.nan)
    for cells, flow in PATHS.values():
        for cell in cells:
            q[:, cell[0], cell[1]] = flow
    if spike is not None:
        q[DAYS.index(datetime.date(2022, 8, 2)), 7, 7] = spike
    return q


def _nc(path: Path, dims: dict, coords: dict, data: dict) -> None:
    with netCDF4.Dataset(path, "w") as nc:
        for name, size in dims.items():
            nc.createDimension(name, size)
        for name, (d, values) in {**coords, **data}.items():
            nc.createVariable(name, "f8", d)[:] = values


def _usgs(path: Path, code: str, sites: dict) -> None:
    """NWIS daily-values JSON: sites = {site: (lat, lon, value or {date: value})}, all days."""
    series = []
    for site, (lat, lon, value) in sites.items():
        for stat, scale in (("Mean", 1.0), ("Maximum", 2.0)):
            values = [{"value": str(scale * (value[d] if isinstance(value, dict) else value)),
                       "dateTime": f"{d}T00:00:00.000", "qualifiers": ["A"]} for d in DAYS]  # fmt: skip
            values.append({"value": "-999999", "dateTime": "2022-08-07T00:00:00.000"})
            series.append({
                "sourceInfo": {"siteName": f"SITE {site}", "siteCode": [{"value": site}],
                               "geoLocation": {"geogLocation": {"latitude": lat, "longitude": lon}}},
                "variable": {"variableCode": [{"value": code}],
                             "options": {"option": [{"value": stat}]}},
                "values": [{"value": values}],
            })  # fmt: skip
    path.write_text(json.dumps({"value": {"timeSeries": series}}))


def make_world(root: Path, spike: float | None = None) -> None:
    root.mkdir(exist_ok=True)
    ldd = _ldd()
    dims = {"lat": len(GLAT), "lon": len(GLON)}
    _nc(root / "ldd.nc", dims, {"lat": (("lat",), GLAT), "lon": (("lon",), GLON)},
        {"ldd": (("lat", "lon"), ldd)})  # fmt: skip
    _nc(root / "uparea.nc", {"latitude": len(GLAT), "longitude": len(GLON)},
        {"latitude": (("latitude",), GLAT), "longitude": (("longitude",), GLON)},
        {"uparea": (("latitude", "longitude"), _uparea(ldd))})  # fmt: skip
    stamps = [(d - datetime.date(2022, 7, 1)).days for d in DAYS]
    with netCDF4.Dataset(root / "glofas.nc", "w") as nc:
        for name, size in (
            ("valid_time", len(DAYS)),
            ("latitude", len(GLAT)),
            ("longitude", len(GLON)),
        ):
            nc.createDimension(name, size)
        t = nc.createVariable("valid_time", "i8", ("valid_time",))
        t.units = "days since 2022-07-01"
        t[:] = stamps
        nc.createVariable("latitude", "f8", ("latitude",))[:] = GLAT
        nc.createVariable("longitude", "f8", ("longitude",))[:] = GLON + 360.0
        nc.createVariable("avg_dis", "f4", ("valid_time", "latitude", "longitude"))[
            :
        ] = _discharge(spike)
    glacier = np.zeros((len(GLAT), len(GLON)))
    glacier[5, 5], glacier[4, 5] = 0.20, 0.01  # A glacial (>= 5 %), E not; B 0
    _nc(root / "glacier.nc", dims, {"lat": (("lat",), GLAT), "lon": (("lon",), GLON)},
        {"basin_glacier_frac": (("lat", "lon"), glacier)})  # fmt: skip
    lon2, lat2 = np.meshgrid(MLON, MLAT)
    h = np.where(MASK > 0, 5.0, 1.0)
    h[4, 2] = 1.0  # a shallow coastal cell (channel depth then channel_min_depth)
    _nc(root / "grd.nc", {"eta_rho": 6, "xi_rho": 8}, {},
        {"lon_rho": (("eta_rho", "xi_rho"), lon2), "lat_rho": (("eta_rho", "xi_rho"), lat2),
         "mask_rho": (("eta_rho", "xi_rho"), MASK.astype(float)), "h": (("eta_rho", "xi_rho"), h)})  # fmt: skip
    jj, ii = np.meshgrid(np.arange(6), np.arange(8), indexing="ij")
    cellval = 100.0 * jj + ii
    _nc(root / "ini.nc", {"time": 1, "s_rho": 2, "eta_rho": 6, "xi_rho": 8, "xi_u": 7, "eta_v": 5}, {},
        {"zeta": (("time", "eta_rho", "xi_rho"), cellval[None]),
         "temp": (("time", "s_rho", "eta_rho", "xi_rho"), np.stack([cellval, cellval + 1000])[None]),
         "salt": (("time", "s_rho", "eta_rho", "xi_rho"), np.full((1, 2, 6, 8), 31.0)),
         "u": (("time", "s_rho", "eta_rho", "xi_u"), np.full((1, 2, 6, 7), 9.0)),
         "ubar": (("time", "eta_rho", "xi_u"), np.full((1, 6, 7), 9.0)),
         "v": (("time", "s_rho", "eta_v", "xi_rho"), np.full((1, 2, 5, 8), 9.0)),
         "vbar": (("time", "eta_v", "xi_rho"), np.full((1, 5, 8), 9.0))})  # fmt: skip
    dates = {d: 1000.0 for d in DAYS}  # ft3/s
    _usgs(root / "q.json", "00060", {
        "G1": (60.225, -149.925, dates),  # at A's pixel (5, 6): 220 km2
        "G2": (60.225, -149.875, {d: 500.0 for d in DAYS}),  # at A's pixel (5, 7): 200 km2
        "G3": (60.125, -149.875, {d: 2000.0 for d in DAYS}),
    })  # fmt: skip
    _usgs(root / "t.json", "00010", {
        "TG": (61.0, -149.0, 6.0), "TN": (61.0, -149.0, 9.0),
        "TO": (60.125, -149.875, {d: 10.0 + DAYS.index(d) for d in DAYS}),  # at B's end, 115 km2
    })  # fmt: skip


GAUGE = """
[[gauge]]
name = "{name}"
usgs = "q.json"
site = "{site}"
lat = {lat}
lon = {lon}
area_km2 = {area}
"""


def gauge(name="Alpha", site="G1", lat=60.225, lon=-149.925, area=225.0) -> str:
    return GAUGE.format(name=name, site=site, lat=lat, lon=lon, area=area)


def config(root: Path, *, share=0.9, end="2022-08-04", period=("2022-08-01", "2022-08-03"),
           own='{ "TO" = 115.0 }', extra="", channel_cells=2, spike=None,
           extend_days=2) -> Path:  # fmt: skip
    """Write the world (once) and a config; `extra` is appended ([[gauge]], [[override]], ...)."""
    if not (root / "ldd.nc").exists():
        make_world(root, spike)
    text = f"""
grid = "grd.nc"
initial = "ini.nc"
glofas = "glofas.nc"
ldd = "ldd.nc"
uparea = "uparea.nc"
glacier = "glacier.nc"
start = "2022-07-31"
end = "{end}"
select_period = ["{period[0]}", "{period[1]}"]
share = {share}
channel_cells = {channel_cells}
extend_days = {extend_days}

[temperature]
series = "t.json"
own = {own}
glacial_site = "TG"
non_glacial_site = "TN"

[review]
zoom = [ {{ name = "inlet", lon = [-150.2, -149.7], lat = [60.0, 60.4] }} ]
label_min_flow = 1
{extra}
"""
    path = root / "rivers.toml"
    path.write_text(text)
    return path


def run(tmp_path, preview=True, **kw):
    """Build into a new folder; returns (summary, out folder, {source id: csv row} by coast cell)."""
    out = tmp_path / ("out_preview" if preview else "out")
    n = 0
    while out.exists():
        n += 1
        out = tmp_path / f"{out.name}{n}"
    summary = rv.build(config(tmp_path / "world", **kw), out, preview=preview)
    return summary, out, rows(out)


def rows(out: Path) -> dict:
    with open(out / "sources.csv", newline="") as f:
        return {(int(r["coast_j"]), int(r["coast_i"])): r for r in csv.DictReader(f)}


def override(river=ID_A, why="test", **keys) -> str:
    lines = ["[[override]]", f'river = "{river}"' if river else "", f'why = "{why}"']
    lines += [f"{k} = {v}" for k, v in keys.items()]
    return "\n".join(lines) + "\n"


# --- selection --------------------------------------------------------------------------------


def test_selection_counts_river_ends_in_the_box(tmp_path):
    s, out, _ = run(tmp_path)
    ends = json.loads((out / "sources.geojson").read_text())["features"]
    ids = {
        f["properties"]["river_id"]
        for f in ends
        if f["properties"]["kind"] == "GloFAS river end"
    }
    assert ids == {
        ID_A,
        ID_B,
        ID_E,
    }  # not the tributary, not C (outside), not D (< 1 m3/s)
    assert s["rivers_found"] == 3
    assert s["flow_glofas_found"] == pytest.approx(135.0, rel=1e-6)  # float32 discharge


@pytest.mark.parametrize("share, kept", [(0.7, 1), (0.9, 2), (0.97, 3), (1.0, 3)])
def test_share_cut_keeps_the_largest(tmp_path, share, kept):
    # A = 100 (74 %), A + B = 130 (96.3 %), + E = 135
    s, _, _ = run(tmp_path, share=share)
    assert s["rivers_kept"] == kept


def test_share_cut_by_hand():
    assert rv._share_cut([100.0, 30.0, 5.0], 0.9) == 2
    assert rv._share_cut([100.0, 30.0, 5.0], 100 / 135) == 1
    assert rv._share_cut([100.0, 30.0, 5.0], 1.0) == 3


def test_ids_stable_when_share_or_period_change(tmp_path):
    _, _, a = run(tmp_path, share=1.0)
    _, _, b = run(tmp_path, share=1.0, period=("2022-07-31", "2022-08-04"))
    _, _, c = run(tmp_path, share=0.9)
    assert source_ids(a) == source_ids(b) == {ID_A, ID_B, ID_E}
    assert source_ids(c) == {ID_A, ID_B}


def source_ids(table: dict) -> set:
    return {v["source_id"] for v in table.values()}


def test_river_id_format():
    assert rv._river_id(60.475, -144.775) == "R60.475N144.775W"
    assert rv._river_id(-33.0, 151.2) == "R33.000S151.200E"


# --- gauges -----------------------------------------------------------------------------------


def test_gauge_matched_by_area_replaces_glofas(tmp_path):
    _, _, r = run(tmp_path, extra=gauge())
    assert float(r[(3, 2)]["flow_m3s"]) == pytest.approx(
        1000 * CFS, abs=0.05
    )  # csv 1 decimal
    assert float(r[(3, 2)]["glofas_m3s"]) == pytest.approx(100.0, abs=0.05)
    assert r[(3, 2)]["name"] == "Alpha"


def test_two_gauges_on_one_end_cell_add(tmp_path):
    extra = gauge() + gauge(
        name="Beta", site="G2", lat=60.225, lon=-149.875, area=200.0
    )
    _, _, r = run(tmp_path, extra=extra)
    assert float(r[(3, 2)]["flow_m3s"]) == pytest.approx(1500 * CFS, abs=0.05)
    assert r[(3, 2)]["name"] == "Alpha+Beta"


def test_gauge_area_mismatch_stops(tmp_path):
    with pytest.raises(ValueError, match="differs"):
        run(tmp_path, extra=gauge(area=400.0))  # closest pixel 240 km2: 40 % off
    assert not (tmp_path / "out_preview").exists()


def test_gauge_on_a_river_below_the_cut_stops(tmp_path):
    b_gauge = gauge(name="Bravo", site="G3", lat=60.125, lon=-149.875, area=115.0)
    with pytest.raises(ValueError, match="not a selected river"):
        run(tmp_path, share=0.7, extra=b_gauge)  # share 0.7 keeps A only


# --- coast, channels, faces --------------------------------------------------------------------


def test_coastal_cell_needs_edge_contact():
    coast = rv._Coast.from_mask(MASK > 0, *np.meshgrid(MLON, MLAT))
    assert not coast.mask[2, 1]  # water on all 4 sides, land only diagonally at (1, 2)
    assert coast.mask[1, 1] and coast.mask[3, 2] and coast.mask[4, 0]
    assert not coast.mask[3, 0]


def test_sources_at_nearest_coastal_cell(tmp_path):
    _, _, r = run(tmp_path)
    assert set(r) == {
        (3, 2),
        (2, 2),
    }  # A next to its end; B (inland, model (1, 5)) at (2, 2)
    assert r[(2, 2)]["source_id"] == ID_B
    # B's end (60.125N, 149.875W) to (60.175N, 150.025W): 0.15 deg lon, 0.05 deg lat
    km = 111.2 * np.hypot(0.05, 0.15 * np.cos(np.deg2rad(60.125)))
    assert float(r[(2, 2)]["max_km_end_to_coast"]) == pytest.approx(km, abs=0.05)


def big_land(open_west=False):
    """12 x 12: water in the lower-left 4 x 4 block, land elsewhere; lon/lat 0.1 deg steps."""
    wet = np.zeros((12, 12), bool)
    wet[:4, :4] = True
    if open_west:
        wet[5:8, 0] = True
    lon, lat = np.meshgrid(np.arange(12) * 0.1, 60 + np.arange(12) * 0.1)
    return wet, lon, lat


def test_channel_points_up_river():
    wet, lon, lat = big_land()
    land = rv._Land.from_mask(wet)
    land.open_edges = dict.fromkeys("SNWE", False)
    coslat = np.cos(np.deg2rad(60.5))
    # target due north of the coastal cell (3, 2): straight up
    ch = rv._channel((3, 2), (lat[9, 2], lon[9, 2]), 2, land, lon, lat, coslat)
    assert ch == [(4, 2), (5, 2)]
    # target due east of (2, 3): straight east
    ch = rv._channel((2, 3), (lat[2, 9], lon[2, 9]), 2, land, lon, lat, coslat)
    assert ch == [(2, 4), (2, 5)]


def test_channel_never_touches_other_water():
    wet, lon, lat = big_land()
    wet[6, 2] = True  # a lake two cells north of (4, 2)
    land = rv._Land.from_mask(wet)
    land.open_edges = dict.fromkeys("SNWE", False)
    coslat = np.cos(np.deg2rad(60.5))
    ch = rv._channel((3, 2), (lat[9, 2], lon[9, 2]), 2, land, lon, lat, coslat)
    # (4, 2) is fine; (5, 2) would touch the lake -> the channel turns to (4, 1) or stops short
    assert (5, 2) not in ch
    assert all(not land.touches_other_water(j, i, (3, 2)) for j, i in ch)


def test_channel_stops_three_cells_from_an_open_edge():
    wet, lon, lat = big_land()
    wet[11, 6] = True  # water on the north edge: N is open
    land = rv._Land.from_mask(wet)
    assert land.open_edges["N"] and not land.open_edges["E"]
    coslat = np.cos(np.deg2rad(60.5))
    # from (3, 3): column 3 is 3 cells from the open west edge, row 3 from the open south edge
    ch = rv._channel((3, 3), (lat[11, 3], lon[11, 3]), 10, land, lon, lat, coslat)
    assert ch[:5] == [(4, 3), (5, 3), (6, 3), (7, 3), (8, 3)]
    assert max(j for j, _ in ch) == 11 - 3  # row 8 is 3 cells from row 11


@pytest.mark.parametrize(
    "beyond, expected",
    [
        ((6, 5), (5, 6, 1, -1)),  # channel going N: v-face above the head, flow south
        ((4, 5), (5, 5, 1, 1)),  # channel going S: v-face below the head, flow north
        ((5, 6), (6, 5, 0, -1)),  # channel going E: u-face east of the head, flow west
        ((5, 4), (5, 5, 0, 1)),  # channel going W: u-face west of the head, flow east
    ],
)
def test_face_indices_and_qbardir(beyond, expected):
    # head (j, i) = (5, 5); CROCO u(i) lies between rho i-1 and i, v(j) between rho j-1 and j
    assert rv._face((5, 5), beyond) == expected


def test_channels_and_faces_in_the_world(tmp_path):
    _, out, r = run(tmp_path, preview=False)
    a, b = r[(3, 2)], r[(2, 2)]
    # A: reserved (3, 3) (its only land neighbour), then east up A
    assert (int(a["channel_cells"]), int(a["head_j"]), int(a["head_i"])) == (2, 3, 4)
    assert [int(a[k]) for k in ("Isrc", "Jsrc", "Dsrc", "qbardir")] == [5, 3, 0, -1]
    # B: reserved (2, 3) (east, towards B's course), then (2, 4) alongside A's channel (allowed)
    assert (int(b["channel_cells"]), int(b["head_j"]), int(b["head_i"])) == (2, 2, 4)
    assert [int(b[k]) for k in ("Isrc", "Jsrc", "Dsrc", "qbardir")] == [5, 2, 0, -1]
    assert_faces_land_to_water(out)


def assert_faces_land_to_water(out: Path) -> None:
    """Every source's face: land on the upstream side, water (its channel head) downstream."""
    with netCDF4.Dataset(out / "croco_grd_rivers.nc") as g:
        m = g["mask_rho"][:]
    for row in rows(out).values():
        isrc, jsrc, dsrc, qdir = (
            int(row[k]) for k in ("Isrc", "Jsrc", "Dsrc", "qbardir")
        )
        low, high = (
            ((jsrc, isrc - 1), (jsrc, isrc))
            if dsrc == 0
            else ((jsrc - 1, isrc), (jsrc, isrc))
        )
        water, land = (high, low) if qdir > 0 else (low, high)
        assert m[water] == 1 and m[land] == 0, row["source_id"]
        assert water == (int(row["head_j"]), int(row["head_i"]))


def test_short_channel_listed(tmp_path):
    # A moved to (1, 1): its land face (1, 2) is 2 cells from the open west edge, so no channel
    s, _, r = run(tmp_path, extra=override(coast="{ j = 1, i = 1 }"))
    assert s["short_channels"] == 1
    assert any("short channel" in item and ID_A in item for item in s["review"])
    assert int(r[(1, 1)]["channel_cells"]) == 0
    assert [int(r[(1, 1)][k]) for k in ("Isrc", "Jsrc", "Dsrc", "qbardir")] == [
        2,
        1,
        0,
        -1,
    ]


def test_delta_row_each_keeps_a_channel_and_face(tmp_path):
    # three side-by-side coastal cells (2..4, 2): each reserves its east neighbour first
    extra = override(delta="{ lon = [-150.05, -150.0], lat = [60.15, 60.30] }")
    _, out, r = run(tmp_path, preview=False, extra=extra)
    assert set(r) == {(2, 2), (3, 2), (4, 2)}
    # each reserved its east neighbour, then cut east alongside the others (channels merge)
    heads = {(int(v["head_j"]), int(v["head_i"])) for v in r.values()}
    assert heads == {(2, 4), (3, 4), (4, 4)}
    assert all(int(v["channel_cells"]) == 2 for v in r.values())
    assert_faces_land_to_water(out)
    with netCDF4.Dataset(out / "croco_grd_rivers.nc") as g:
        assert (
            g["mask_rho"][2, 3] == g["mask_rho"][3, 3] == g["mask_rho"][4, 3] == 1
        )  # merged


def test_reserved_cell_not_taken_by_another_source():
    wet, _, _ = big_land()
    land = rv._Land.from_mask(wet)
    land.open_edges = dict.fromkeys("SNWE", False)
    land.reserved[(4, 3)] = 1
    assert not land.can_cut(4, 3, (3, 2), [], owner=0)
    assert land.can_cut(4, 3, (3, 3), [], owner=1)


def test_concave_corner_moves_a_neighbour_to_its_other_face():
    # A = (5, 5) has one land neighbour, (6, 5); B = (6, 4) reserves it first (target east),
    # then A finds it taken: B moves to its next-best free face and A gets (6, 5)
    wet = np.zeros((12, 12), bool)
    wet[:6, :] = True
    wet[6, 4] = True
    lon, lat = np.meshgrid(np.arange(12) * 0.1, 60 + np.arange(12) * 0.1)
    land = rv._Land.from_mask(wet)
    w = SimpleNamespace(lon=lon, lat=lat)
    coslat = np.cos(np.deg2rad(60.5))

    def source(cell, up):
        main = SimpleNamespace(up=up, name="x", river=SimpleNamespace(id=f"R{cell}"))
        return SimpleNamespace(cell=cell, main=main)

    b, a = source((6, 4), (60.6, 1.5)), source((5, 5), (61.0, 0.5))
    others = [(b, 2), (a, 2)]
    rv._reserve(b, 0, 2, land, w, coslat, others)
    assert land.reserved == {(6, 5): 0}
    rv._reserve(a, 1, 2, land, w, coslat, others)
    assert land.reserved[(6, 5)] == 1
    assert [c for c, o in land.reserved.items() if o == 0] in ([(7, 4)], [(6, 3)])
    # no other free face for the holder: still an error
    land2 = rv._Land.from_mask(wet)
    land2.reserved[(6, 5)] = 0
    land2.reserved[(7, 4)] = 2
    land2.reserved[(6, 3)] = 3
    blocked = SimpleNamespace(cell=(0, 0), main=a.main)
    others3 = [*others, ([(7, 4)], None), ([(6, 3)], None)]
    others3[2], others3[3] = (
        (blocked, [(7, 4)]),
        (blocked, [(6, 3)]),
    )  # exact channels: fixed
    with pytest.raises(ValueError, match="no free land face"):
        rv._reserve(a, 1, 2, land2, w, coslat, others3)


def test_delta_cell_sharing_its_only_land_cell_is_dropped():
    # (5, 5) and (6, 4) both have the single land neighbour (6, 5)
    wet = np.zeros((12, 12), bool)
    wet[:6, :] = True
    wet[6, :5] = True
    wet[7, :5] = True

    def part(cell, river):
        return SimpleNamespace(cell=cell, river=river, name="", flow=None, glofas=None)

    delta = SimpleNamespace(id="D", name="Delta", delta={}, flow=np.array([30.0]),
                            glofas=np.array([3.0]))  # fmt: skip
    other = SimpleNamespace(id="R", name=None, delta=None)
    # the other river's cell (6, 4) keeps the land cell; the delta's (5, 5) is dropped and the
    # delta's flow goes to its remaining cells
    parts = [
        part((5, 5), delta),
        part((5, 7), delta),
        part((5, 8), delta),
        part((6, 4), other),
    ]
    kept = rv._drop_faceless_delta_cells(parts, wet)
    assert [p.cell for p in kept] == [(5, 7), (5, 8), (6, 4)]
    assert [p.name for p in kept[:2]] == ["Delta 1/2", "Delta 2/2"]
    assert kept[0].flow[0] == 15.0 and kept[1].glofas[0] == 1.5
    # all cells matched: nothing changes
    parts = [part((5, 7), delta), part((5, 8), delta)]
    assert rv._drop_faceless_delta_cells(parts, wet) is parts


def test_channels_may_touch_other_channels_not_original_water():
    wet, _, _ = big_land()
    land = rv._Land.from_mask(wet)
    land.wet[4:7, 5] = True  # another source's channel
    assert not land.touches_other_water(5, 4, (3, 3))
    wet[6, 4] = True  # original water
    land = rv._Land.from_mask(wet)
    assert land.touches_other_water(5, 4, (3, 3))


def test_cell_beyond_head_kept_land():
    wet, _, _ = big_land()
    land = rv._Land.from_mask(wet)
    land.reserved[(4, 2)] = 0
    land.wet[6, 2] = True  # a larger source's channel where this head's face would open
    src = rv._Source((3, 2), [], np.zeros(1), np.zeros(1), np.zeros(1), 0.0)
    src.channel = [(4, 2), (5, 2)]
    assert rv._open_face(src, 0, land) == (
        5,
        2,
    )  # shortened: face between (4, 2) and (5, 2)
    assert src.channel == [(4, 2)]
    land.kept.add((5, 2))
    assert not land.can_cut(5, 2, (3, 3), [], owner=1)


# --- temperature --------------------------------------------------------------------------------


def test_temperature_own_glacial_non_glacial(tmp_path):
    _, _, r = run(tmp_path, share=1.0)
    assert (
        r[(3, 2)]["temp_from"] == "glacial (TG)" and float(r[(3, 2)]["temp_C"]) == 6.0
    )
    assert (
        r[(4, 2)]["temp_from"] == "non-glacial (TN)"
        and float(r[(4, 2)]["temp_C"]) == 9.0
    )
    # own: TO is 10 + k on day k from 07-27, select_period 08-01..08-03 -> days 5..7 -> 16.0
    assert (
        r[(2, 2)]["temp_from"] == "own gauge (TO)"
        and float(r[(2, 2)]["temp_C"]) == 16.0
    )


def test_temperature_flow_weighted_in_a_shared_cell(tmp_path):
    # merge B (30 m3/s, own 16 C) into A (100, 6 C): (100*6 + 30*16) / 130
    _, _, r = run(tmp_path, extra=override(ID_B, merge_into=f'"{ID_A}"'))
    assert float(r[(3, 2)]["temp_C"]) == pytest.approx((600 + 480) / 130, abs=0.005)


# --- times -----------------------------------------------------------------------------------


def test_glofas_end_of_day_stamp_to_noon():
    stamp = np.array(["2022-08-02T00:00"], dtype="datetime64[s]")
    assert rv._glofas_midday(stamp)[0] == np.datetime64("2022-08-01T12:00")
    assert rv._usgs_time("2022-08-01T00:00:00.000") == np.datetime64("2022-08-01T12:00")


def test_interpolation_linear_and_covered():
    t = np.array(["2022-08-01T00", "2022-08-02T00"], dtype="datetime64[s]")
    at = np.array(["2022-08-01T06"], dtype="datetime64[s]")
    assert rv._interp(t, np.array([10.0, 14.0]), at, "x")[0] == pytest.approx(11.0)
    with pytest.raises(ValueError, match="do not cover"):
        rv._interp(
            t,
            np.array([10.0, 14.0]),
            np.array(["2022-08-03T00"], dtype="datetime64[s]"),
            "x",
        )


def test_runoff_times_at_noon_from_glofas_records(tmp_path):
    _, out, _ = run(tmp_path, preview=False, spike=77.0)
    with netCDF4.Dataset(out / "croco_runoff.nc") as nc:
        t = nc["qbar_time"][:]
        first = (datetime.date(2022, 7, 31) - datetime.date(1900, 1, 1)).days + 0.5
        np.testing.assert_allclose(t, first + np.arange(5))  # 07-31 .. 08-04 at noon
        names = [str(netCDF4.chartostring(n)) for n in nc["runoff_name"][:]]
        b = names.index(ID_B)
        # the record stamped 08-02 00:00 is the mean of 08-01 -> 08-01 noon = index 1
        np.testing.assert_allclose(nc["Qbar"][b], [30, 77, 30, 30, 30], rtol=1e-6)


@pytest.mark.parametrize("end, held", [("2022-08-07", 1), ("2022-08-08", 4)])
def test_short_series_held_and_listed(tmp_path, end, held):
    # GloFAS (stamp - 12 h) ends 08-06 noon, USGS 08-07 noon. End 08-07: GloFAS 1 day short;
    # end 08-08: GloFAS 2 days, and the three temperature series (TG, TN, TO) 1 day short
    s, out, _ = run(tmp_path, end=end, extend_days=2)
    items = [i for i in s["review"] if i.startswith("series held")]
    assert len(items) == held
    assert "series held: GloFAS discharge" in (out / "SOURCES.md").read_text()


def test_series_three_days_short_fails(tmp_path):
    with pytest.raises(ValueError, match="3 days short"):
        run(tmp_path, end="2022-08-09")


def test_extend_days_zero_requires_full_cover(tmp_path):
    with pytest.raises(ValueError, match="do not cover"):
        run(tmp_path, end="2022-08-07", extend_days=0)


def test_series_must_cover_the_records(tmp_path):
    with pytest.raises(ValueError, match="do not cover"):
        run(tmp_path, end="2022-08-09")  # USGS series end 08-07, GloFAS 08-06 noon


# --- overrides ----------------------------------------------------------------------------------


def test_override_drop(tmp_path):
    s, _, r = run(tmp_path, extra=override(ID_B, drop="true"))
    assert set(r) == {(3, 2)} and s["rivers_kept"] == 1


def test_override_keep(tmp_path):
    s, _, r = run(tmp_path, extra=override(ID_E, keep="true"))
    assert s["rivers_kept"] == 3 and (4, 2) in r


def test_override_add(tmp_path):
    extra = override(None, add='{ name = "Newriver", lat = 60.13, lon = -150.06, up_lat = 60.0, '
                     'up_lon = -149.9 }', flow="{ constant = 7.0 }")  # fmt: skip
    _, _, r = run(tmp_path, extra=extra)
    assert r[(1, 1)]["name"] == "Newriver" and float(r[(1, 1)]["flow_m3s"]) == 7.0
    assert r[(1, 1)]["source_id"] == "A60.130N150.060W"


@pytest.mark.parametrize(
    "spec, expected",
    [
        ("{ scale = 1.3 }", 130.0),
        ("{ constant = 50.0 }", 50.0),
    ],
)
def test_override_flow(tmp_path, spec, expected):
    _, _, r = run(tmp_path, extra=override(flow=spec))
    assert float(r[(3, 2)]["flow_m3s"]) == pytest.approx(expected, abs=0.05)


def test_override_flow_gauge(tmp_path):
    # sites are looked up in the [[gauge]] usgs files; G2 = 500 ft3/s
    _, _, r = run(tmp_path, extra=gauge() + override(ID_B, flow='{ gauge = "G2" }'))
    assert float(r[(2, 2)]["flow_m3s"]) == pytest.approx(500 * CFS, abs=0.05)


def test_override_flow_and_temperature_files(tmp_path):
    world = tmp_path / "world"
    make_world(world)
    (world / "q.csv").write_text(
        "date,m3s\n" + "".join(f"{d},{40 + k}\n" for k, d in enumerate(DAYS))
    )
    (world / "t.csv").write_text("date,C\n" + "".join(f"{d},3.5\n" for d in DAYS))
    extra = override(flow='{ file = "q.csv" }', temperature='{ file = "t.csv" }')
    _, _, r = run(tmp_path, extra=extra)
    assert float(r[(3, 2)]["flow_m3s"]) == pytest.approx(
        46.0
    )  # days 5..7 -> 45, 46, 47
    assert (
        float(r[(3, 2)]["temp_C"]) == 3.5
        and r[(3, 2)]["temp_from"] == "override (file t.csv)"
    )


@pytest.mark.parametrize(
    "spec, temp, origin",
    [
        ("{ constant = 6.5 }", 6.5, "override (constant)"),
        ('{ gauge = "TN" }', 9.0, "override (gauge TN)"),
    ],
)
def test_override_temperature(tmp_path, spec, temp, origin):
    _, _, r = run(tmp_path, extra=override(temperature=spec))
    assert float(r[(3, 2)]["temp_C"]) == temp and r[(3, 2)]["temp_from"] == origin


@pytest.mark.parametrize("spec", ["{ j = 4, i = 2 }", "{ lat = 60.28, lon = -150.02 }"])
def test_override_coast(tmp_path, spec):
    _, _, r = run(tmp_path, extra=override(coast=spec))
    assert r[(4, 2)]["source_id"] == ID_A and (3, 2) not in r


def test_override_coast_must_be_coastal(tmp_path):
    with pytest.raises(ValueError, match="not a coastal water cell"):
        run(tmp_path, extra=override(coast="{ j = 2, i = 1 }"))


def test_override_channel_length_zero(tmp_path):
    s, _, r = run(tmp_path, extra=override(channel="0"))
    a = r[(3, 2)]
    assert (
        int(a["channel_cells"]) == 0
    )  # face to the land neighbour towards the river: east
    assert [int(a[k]) for k in ("Isrc", "Jsrc", "Dsrc", "qbardir")] == [3, 3, 0, -1]
    assert s["short_channels"] == 0  # asked for 0


def test_override_channel_exact_cells(tmp_path):
    _, _, r = run(tmp_path, extra=override(channel="[[3, 3]]"))
    assert (int(r[(3, 2)]["channel_cells"]), int(r[(3, 2)]["head_i"])) == (1, 3)


def test_override_channel_exact_cells_checked(tmp_path):
    with pytest.raises(ValueError, match="not next to"):
        run(tmp_path, extra=override(channel="[[4, 3]]"))  # diagonal to (3, 2)
    with pytest.raises(ValueError, match="not land free to cut"):
        run(tmp_path, extra=override(channel="[[3, 3], [3, 2]]"))  # back into water


def test_override_delta_split_evenly(tmp_path):
    extra = override(delta="{ lon = [-150.05, -150.0], lat = [60.15, 60.30] }")
    s, _, r = run(tmp_path, extra=extra)
    assert set(r) == {(2, 2), (3, 2), (4, 2)}  # the coastal cells at i = 2
    assert float(r[(3, 2)]["flow_m3s"]) == pytest.approx(100 / 3, abs=0.05)
    assert float(r[(2, 2)]["flow_m3s"]) == pytest.approx(
        100 / 3 + 30, abs=0.05
    )  # shares with B
    assert s["flow_sources"] == pytest.approx(130.0, rel=1e-6)


def test_override_mouths_replace_the_joined_river(tmp_path):
    mouths = ('[ { name = "North", lat = 60.28, lon = -150.03, up_lat = 60.3, up_lon = -149.9, '
              'gauge = "G2" }, { name = "South", lat = 60.12, lon = -150.08, up_lat = 60.1, '
              "up_lon = -149.9 } ]")  # fmt: skip
    _, _, r = run(tmp_path, extra=gauge() + override(mouths=mouths))
    assert (3, 2) not in r  # A's own end is replaced
    assert r[(4, 2)]["name"] == "North"
    assert float(r[(4, 2)]["flow_m3s"]) == pytest.approx(
        500 * CFS, abs=0.05
    )  # its gauge
    assert float(r[(1, 1)]["flow_m3s"]) == pytest.approx(
        50.0, abs=0.05
    )  # GloFAS 100 / 2


def test_override_merge_into(tmp_path):
    _, _, r = run(tmp_path, extra=override(ID_B, merge_into=f'"{ID_A}"'))
    assert set(r) == {(3, 2)} and float(r[(3, 2)]["flow_m3s"]) == pytest.approx(
        130.0, abs=0.05
    )
    assert r[(3, 2)]["river_ids"] == f"{ID_A}+{ID_B}"


def test_override_unknown_id_stops(tmp_path):
    with pytest.raises(ValueError, match="no river R1.000N1.000W"):
        run(tmp_path, extra=override("R1.000N1.000W", drop="true"))
    assert not list(tmp_path.glob("out*"))


@pytest.mark.parametrize(
    "keys",
    [
        {"drop": "true", "flow": "{ scale = 2.0 }"},
        {"delta": "{ lon = [0, 1], lat = [0, 1] }", "coast": "{ j = 3, i = 2 }"},
        {"merge_into": f'"{ID_B}"', "channel": "1"},
        {"flow": "{ scale = 2.0, constant = 1.0 }"},
    ],
)
def test_override_contradiction_stops(tmp_path, keys):
    with pytest.raises(ValueError):
        run(tmp_path, extra=override(**keys))
    assert not list(tmp_path.glob("out*"))


def test_override_contradiction_across_entries_stops(tmp_path):
    extra = override(ID_B, drop="true") + override(ID_B, flow="{ scale = 2.0 }")
    with pytest.raises(ValueError, match="dropped by another override"):
        run(tmp_path, extra=extra)


def test_override_needs_why(tmp_path):
    with pytest.raises(ValueError, match="why"):
        run(tmp_path, extra=override(why="", drop="true"))


def test_overrides_listed_in_sources_md(tmp_path):
    extra = override(why="too cold by eye", flow="{ scale = 1.3 }") + override(
        ID_B, why="gone", drop="true"
    )
    s, out, _ = run(tmp_path, extra=extra)
    text = (out / "SOURCES.md").read_text()
    assert f"{ID_A}: flow: too cold by eye" in text and f"{ID_B}: drop: gone" in text
    assert any("too cold by eye" in item for item in s["review"])


# --- outputs ------------------------------------------------------------------------------------


def test_preview_writes_review_only(tmp_path):
    _, out, _ = run(tmp_path, preview=True)
    assert all((out / f).exists() for f in REVIEW_FILES)
    assert not any((out / f).exists() for f in CROCO_FILES)


def test_full_build_writes_everything(tmp_path):
    _, out, _ = run(tmp_path, preview=False)
    assert all((out / f).exists() for f in REVIEW_FILES + CROCO_FILES)


def test_runoff_variables_and_units(tmp_path):
    _, out, _ = run(tmp_path, preview=False)
    with netCDF4.Dataset(out / "croco_runoff.nc") as nc:
        assert nc["Qbar"].dimensions == (
            "n_qbar",
            "qbar_time",
        )  # get_psource.F reads (rec, Nsrc)
        assert nc["temp_src"].dimensions == ("n_qbar", "temp_src_time")
        assert nc["salt_src"].dimensions == ("n_qbar", "salt_src_time")
        assert nc["qbar_time"].units == "days since 1900-01-01 00:00:00"
        assert nc["Qbar"].units == "m3 s-1" and nc["temp_src"].units == "degree Celsius"
        assert nc["salt_src"].units == "psu" and float(nc["salt_src"][:].max()) == 0.0
        assert nc.dimensions["n_qbar"].size == 2


def test_psource_block_for_croco_in(tmp_path):
    _, out, _ = run(tmp_path, preview=False)
    lines = (out / "croco_in_psource.txt").read_text().splitlines()
    assert lines[0].startswith("psource_ncfile:")
    assert lines[1].strip() == "croco_runoff.nc" and lines[2].strip() == "2"
    assert lines[3].split()[:6] == ["5", "3", "0", "-1", "T", "T"]  # A first (largest)
    assert lines[4].split()[:6] == ["5", "2", "0", "-1", "T", "T"]


def test_grid_masks_consistent_and_channel_depth(tmp_path):
    _, out, _ = run(tmp_path, preview=False, share=1.0)
    with netCDF4.Dataset(out / "croco_grd_rivers.nc") as g:
        m = g["mask_rho"][:]
        assert {(int(j), int(i)) for j, i in np.argwhere(m > MASK)} == {
            (3, 3), (3, 4), (2, 3), (2, 4), (4, 3), (4, 4)}  # fmt: skip
        np.testing.assert_array_equal(g["mask_u"][:], m[:, :-1] * m[:, 1:])
        np.testing.assert_array_equal(g["mask_v"][:], m[:-1, :] * m[1:, :])
        np.testing.assert_array_equal(
            g["mask_psi"][:], m[:-1, :-1] * m[:-1, 1:] * m[1:, :-1] * m[1:, 1:]
        )
        h = g["h"][:]
        assert h[3, 3] == h[3, 4] == 5.0  # A's coastal cell is 5 m deep
        assert h[4, 3] == 2.0  # E's coastal cell (4, 2) is 1 m: channel_min_depth


def test_initial_new_water_cells_equal_their_coastal_cell(tmp_path):
    _, out, _ = run(tmp_path, preview=False)
    with netCDF4.Dataset(out / "croco_ini_rivers.nc") as nc:
        temp, zeta = nc["temp"][0], nc["zeta"][0]
        for cell, coast in (
            ((3, 3), (3, 2)),
            ((3, 4), (3, 2)),
            ((2, 3), (2, 2)),
            ((2, 4), (2, 2)),
        ):
            np.testing.assert_array_equal(
                temp[:, cell[0], cell[1]], temp[:, coast[0], coast[1]]
            )
            assert zeta[cell] == zeta[coast]
        assert temp[0, 0, 7] == 7.0  # untouched land cell keeps its value
        assert (
            nc["ubar"][0, 3, 2] == 0.0
        )  # newly wet u-face between (3, 2) and (3, 3) at rest
        assert nc["ubar"][0, 0, 0] == 9.0


def wet_reference(root: Path, dry: list, deep: dict) -> str:
    """Reference run sea level: model water wet in both records except `dry` cells (dry, -999, in
    record 1); `deep` = {cell: h} deepens the grid there. Returns the config lines."""
    if not (root / "ldd.nc").exists():
        make_world(root)
    z = np.where(MASK > 0, 0.1, -999.0)[None].repeat(2, axis=0)
    for c in dry:
        z[1][c] = -999.0
    _nc(root / "ref.nc", {"time": 2, "eta_rho": 6, "xi_rho": 8}, {},
        {"zeta": (("time", "eta_rho", "xi_rho"), z)})  # fmt: skip
    with netCDF4.Dataset(root / "grd.nc", "a") as g:
        for c, depth in deep.items():
            g["h"][c] = depth
    return 'wet_reference = "ref.nc"\n'


# Drying band: columns 1-2 of rows 2-4. A (3, 2) -> (3, 0), 2 steps, h 8; B (2, 2): (2, 0) and (1, 1)
# both 2 steps, (1, 1) deeper (6); E (4, 2) -> (4, 0), h 5 (5 m water, its coastal cell 1 m).
DRY_BAND = [(j, i) for j in (2, 3, 4) for i in (1, 2)]


def carved_run(tmp_path, **kw):
    world = tmp_path / "world"
    lines = wet_reference(world, DRY_BAND, {(3, 0): 8.0, (1, 1): 6.0})
    # the top-level keys must come before any table: put them at the start of the config
    path = config(world, share=1.0, **kw)
    path.write_text(lines + path.read_text())
    out = tmp_path / "out"
    summary = rv.build(path, out)
    return summary, out, rows(out)


def test_carve_across_drying_cells_to_always_wet(tmp_path):
    summary, out, r = carved_run(tmp_path)
    assert summary["carved_sources"] == 3
    assert (r[(3, 2)]["carve_cells"], r[(3, 2)]["carve_depth_m"]) == ("2", "8.00")
    assert (r[(2, 2)]["carve_cells"], r[(2, 2)]["carve_depth_m"]) == ("2", "6.00")
    assert (r[(4, 2)]["carve_cells"], r[(4, 2)]["carve_depth_m"]) == ("2", "5.00")
    with netCDF4.Dataset(out / "croco_grd_rivers.nc") as g:
        h = g["h"][:]
        # A's coastal cell and the one beyond it, on to (3, 0)
        assert h[3, 2] == h[3, 1] == 8.0
        assert h[3, 3] == h[3, 4] == 8.0  # A's channel follows its carved coastal cell
        assert h[2, 2] == h[2, 1] == 6.0  # B: the deeper of two equally near wet cells
        # E: 1 m coastal cell -> 5 m, and its channel with it
        assert h[4, 2] == h[4, 1] == 5.0 and h[4, 3] == 5.0
        # the always-wet cells are untouched; carving adds no water
        assert h[1, 1] == 6.0 and h[3, 0] == 8.0 and h[2, 0] == 5.0
        np.testing.assert_array_equal(g["mask_rho"][:][:, :3], MASK[:, :3])
    text = (out / "SOURCES.md").read_text()
    assert "carved: source" in text and "to always-wet (3, 0)" in text


def test_carve_never_makes_cells_shallower(tmp_path):
    world = tmp_path / "world"
    make_world(world)
    with netCDF4.Dataset(world / "grd.nc", "a") as g:
        g["h"][3, 1] = 12.0
    _, out, _ = carved_run(tmp_path)
    with netCDF4.Dataset(out / "croco_grd_rivers.nc") as g:
        assert g["h"][3, 1] == 12.0 and g["h"][3, 2] == 8.0


def test_carved_cells_take_the_wet_cells_initial_values(tmp_path):
    _, out, _ = carved_run(tmp_path)
    with netCDF4.Dataset(out / "croco_ini_rivers.nc") as nc:
        zeta, temp = nc["zeta"][0], nc["temp"][0]
        # carved cells, then A's channel from its (carved) coastal cell
        for cell in ((3, 2), (3, 1), (3, 3), (3, 4)):
            assert zeta[cell] == 300.0  # cell (3, 0)'s value (100 j + i)
            np.testing.assert_array_equal(temp[:, cell[0], cell[1]], [300.0, 1300.0])
        assert zeta[2, 2] == zeta[2, 1] == 101.0  # B's from (1, 1)


def test_carve_skips_wet_but_shallow_cells(tmp_path):
    world = tmp_path / "world"
    # (3, 0) wet throughout but 1 m deep: a perched pond, not a target
    lines = wet_reference(world, DRY_BAND, {(3, 0): 1.0, (1, 1): 6.0})
    path = config(world, share=1.0)
    path.write_text(lines + path.read_text())
    rv.build(path, tmp_path / "out", preview=True)
    r = rows(tmp_path / "out")
    # A (3, 2): (3, 0) no longer counts; next nearest at 3 steps: (2, 0), (4, 0) (5 m) or (1, 1) (6 m)
    assert (r[(3, 2)]["carve_cells"], r[(3, 2)]["carve_depth_m"]) == ("3", "6.00")


def test_carve_too_far_stops(tmp_path):
    world = tmp_path / "world"
    lines = wet_reference(world, DRY_BAND, {})
    path = config(world, share=1.0)
    path.write_text(lines + "carve_max_cells = 1\n" + path.read_text())
    with pytest.raises(ValueError, match="no always-wet cell within 1 cells"):
        rv.build(path, tmp_path / "out")
    assert not (tmp_path / "out").exists()


def test_no_carve_without_wet_reference(tmp_path):
    summary, _, r = run(tmp_path, preview=False, share=1.0)
    assert summary["carved_sources"] == 0
    assert all(row["carve_cells"] == "0" for row in r.values())


def test_wet_reference_on_another_grid_stops(tmp_path):
    world = tmp_path / "world"
    make_world(world)
    _nc(world / "ref.nc", {"time": 1, "eta_rho": 5, "xi_rho": 8}, {},
        {"zeta": (("time", "eta_rho", "xi_rho"), np.zeros((1, 5, 8)))})  # fmt: skip
    path = config(world)
    path.write_text('wet_reference = "ref.nc"\n' + path.read_text())
    with pytest.raises(ValueError, match="grid is"):
        rv.build(path, tmp_path / "out", preview=True)


def test_refuses_existing_out(tmp_path):
    out = tmp_path / "out"
    out.mkdir()
    with pytest.raises(FileExistsError):
        rv.build(config(tmp_path / "world"), out)


def test_nothing_written_on_failure(tmp_path, monkeypatch):
    def boom(*args):
        raise OSError("disk full")

    monkeypatch.setattr(rv, "_write_ini", boom)
    with pytest.raises(OSError, match="disk full"):
        run(tmp_path, preview=False)
    assert sorted(p.name for p in tmp_path.iterdir()) == ["world"]


def test_missing_input_file_stops(tmp_path):
    path = config(tmp_path / "world")
    path.write_text(path.read_text().replace('"grd.nc"', '"nope.nc"'))
    with pytest.raises(FileNotFoundError, match="nope.nc"):
        rv.build(path, tmp_path / "out")


@pytest.mark.parametrize(
    "old, new, match",
    [
        ('start = "2022-07-31"', 'start = "2022-08-05"', "before"),
        ("share = 0.9", "share = 1.5", "share"),
        ("share = 0.9", "share = 0.9\nshre = 1", "unknown"),
    ],
)
def test_bad_config_stops(tmp_path, old, new, match):
    path = config(tmp_path / "world")
    path.write_text(path.read_text().replace(old, new))
    with pytest.raises(ValueError, match=match):
        rv.build(path, tmp_path / "out")


# --- CLI ------------------------------------------------------------------------------------------


def test_cli_preview(tmp_path, monkeypatch, capsys):
    path = config(tmp_path / "world")
    monkeypatch.setattr(
        sys, "argv", ["croco-rivers", str(path), str(tmp_path / "o"), "--preview"]
    )
    assert cli.main() == 0
    text = capsys.readouterr().out
    assert "rivers kept: 2" in text and "sources: 2" in text
    assert not (tmp_path / "o" / "croco_runoff.nc").exists()


def test_cli_error_exit_code(tmp_path, monkeypatch, capsys):
    monkeypatch.setattr(
        sys, "argv", ["croco-rivers", str(tmp_path / "none.toml"), str(tmp_path / "o")]
    )
    assert cli.main() == 1
    assert "error" in capsys.readouterr().err
