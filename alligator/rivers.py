"""Turn GloFAS river discharge into CROCO river point sources for a model grid.

Design: alligator/design/rivers.md.

Index conventions used throughout: GloFAS cells are (row, col) in the files' own order (latitude
descending); model cells are (j, i) 0-based on the rho grid, which equals CROCO's Fortran rho index
(rho variables are read from Fortran index 0, nf_fread.F). A u-face (Dsrc = 0) with Isrc = i lies
between rho cells i-1 and i (setup_grid1.F: umask(i,j) = rmask(i,j)*rmask(i-1,j)); a v-face (Dsrc = 1)
with Jsrc = j between rho rows j-1 and j. CROCO multiplies Qbar by qbardir (get_vbc.F), and a positive
Qbar flows towards +xi / +eta (step2d.F, step3d_uv2.F).
"""

import csv
import datetime
import hashlib
import json
import math
import shutil
import tempfile
import tomllib
from dataclasses import dataclass, field
from importlib import metadata
from pathlib import Path

import netCDF4
import numpy as np
import xarray as xr
from matplotlib.figure import Figure
from scipy.ndimage import binary_dilation
from scipy.spatial import cKDTree

KM_PER_DEG = 111.2
UPSTREAM_KM = (
    10.0  # length of GloFAS course followed upstream for the channel direction
)
MIN_FLOW = 1.0  # m3/s: river ends below this mean flow are not counted
GAUGE_WINDOW = 2  # GloFAS pixels around a gauge searched for the drainage-area match
AREA_TOLERANCE = 0.20  # largest relative drainage-area mismatch accepted for a gauge
EDGE_CELLS = 3  # channel cells stay at least this many cells from an open edge
FAR_KM = (
    25.0  # end cells farther than this from their coastal cell are listed for review
)
DRY_BELOW = -900.0  # CROCO writes sea level in dry cells (WET_DRY) as -999
FT3_TO_M3 = 0.3048**3
NO_DATA = -999.0  # USGS values below this are missing (-999999)
# PCRaster keypad directions (5 = river end); rows go south (latitude descending)
STEP = {
    1: (1, -1),
    2: (1, 0),
    3: (1, 1),
    4: (0, -1),
    6: (0, 1),
    7: (-1, -1),
    8: (-1, 0),
    9: (-1, 1),
}
FOUR = ((0, 1), (0, -1), (1, 0), (-1, 0))

TOP_KEYS = {
    "grid", "initial", "glofas", "ldd", "uparea", "glacier", "start", "end", "select_period",
    "share", "origin", "channel_cells", "channel_min_depth", "extend_days", "gauge", "temperature", "review",
    "override", "wet_reference", "carve_max_cells",
}  # fmt: skip
REQUIRED = ("grid", "initial", "glofas", "ldd", "uparea", "glacier", "start", "end",
            "select_period", "temperature")  # fmt: skip
GAUGE_KEYS = {"name", "usgs", "site", "lat", "lon", "area_km2"}
TEMP_KEYS = {
    "series",
    "own",
    "glacial_site",
    "non_glacial_site",
    "glacial_fraction",
    "salinity",
}
OVERRIDE_KEYS = {"river", "add", "why", "drop", "keep", "flow", "temperature", "coast", "channel",
                 "delta", "mouths", "merge_into"}  # fmt: skip
EFFECT_KEYS = OVERRIDE_KEYS - {"river", "add", "why", "drop"}
EXCLUSIVE = [  # override keys that contradict each other in one river's overrides
    ("delta", "mouths"), ("delta", "coast"), ("delta", "merge_into"), ("mouths", "coast"),
    ("mouths", "merge_into"), ("merge_into", "coast"), ("merge_into", "channel"),
]  # fmt: skip
PATH_KEYS = ("grid", "initial", "glofas", "ldd", "uparea", "glacier")


# --- data ----------------------------------------------------------------------


@dataclass
class _River:
    """One river: a GloFAS end cell (or an `add` override); series are daily on the day axis."""

    id: str
    lat: float
    lon: float
    glofas: np.ndarray
    flow: np.ndarray
    rank_flow: float  # GloFAS mean over select_period [m3/s]
    up: tuple[float, float]
    trace: list[tuple[float, float]]
    cell: tuple[int, int] | None = None  # GloFAS end cell (row, col)
    name: str = ""
    glacier: float = 0.0
    gauges: list[str] = field(default_factory=list)
    temp: np.ndarray | None = None
    temp_from: str = ""
    coast: dict | None = None
    channel: int | list | None = None
    delta: dict | None = None
    mouths: list | None = None
    merge_into: str | None = None
    overrides: list[str] = field(default_factory=list)


@dataclass
class _Part:
    """A river, or a share of one (delta cell, mouth), placed at one coastal cell."""

    river: _River
    name: str
    lat: float
    lon: float
    flow: np.ndarray
    glofas: np.ndarray
    up: tuple[float, float]
    trace: list[tuple[float, float]]
    cell: tuple[int, int] | None = None
    site: str | None = None
    temp: np.ndarray | None = None
    temp_from: str = ""
    km: float = 0.0


@dataclass
class _Source:
    cell: tuple[int, int]
    parts: list[_Part]
    flow: np.ndarray
    glofas: np.ndarray
    temp: np.ndarray
    glacier: float
    channel: list[tuple[int, int]] = field(default_factory=list)
    face: tuple[int, int, int, int] = (0, 0, 0, 0)  # Isrc, Jsrc, Dsrc, qbardir
    want: int = 0  # channel length asked for
    # drying cells deepened, coast first
    carve: list[tuple[int, int]] = field(default_factory=list)
    carve_to: tuple[int, int] | None = None  # the always-wet cell the carve reaches
    carve_depth: float = 0.0

    @property
    def main(self) -> _Part:
        return self.parts[0]

    @property
    def head(self) -> tuple[int, int]:
        return self.channel[-1] if self.channel else self.cell


# --- config ----------------------------------------------------------------------


def _day(text: str) -> np.datetime64:
    try:
        return np.datetime64(datetime.date.fromisoformat(str(text)), "D")
    except ValueError as e:
        raise ValueError(f"not a date (YYYY-MM-DD): {text}") from e


def _resolve(base: Path, value) -> Path:
    path = (base / str(value)).resolve()
    if not path.exists():
        raise FileNotFoundError(f"{path} does not exist (from the config)")
    return path


def _check_keys(table: dict, allowed: set, where: str) -> None:
    unknown = set(table) - allowed
    if unknown:
        raise ValueError(f"{where}: unknown key(s) {sorted(unknown)}")


def _load_config(path: Path) -> dict:
    """Read the TOML config, resolve paths relative to it, check it (Behaviour 1)."""
    path = Path(path).resolve()
    text = path.read_text()
    cfg = tomllib.loads(text)
    _check_keys(cfg, TOP_KEYS, path.name)
    missing = [k for k in REQUIRED if k not in cfg]
    if missing:
        raise ValueError(f"{path.name}: missing {missing}")
    base = path.parent
    cfg["_path"], cfg["_text"] = path, text
    for key in PATH_KEYS:
        cfg[key] = _resolve(base, cfg[key])
    cfg["start"], cfg["end"] = _day(cfg["start"]), _day(cfg["end"])
    if cfg["start"] >= cfg["end"]:
        raise ValueError(f"start {cfg['start']} must be before end {cfg['end']}")
    sel = [_day(d) for d in cfg["select_period"]]
    if len(sel) != 2 or sel[0] > sel[1]:
        raise ValueError("select_period must be [first day, last day]")
    cfg["select_period"] = sel
    cfg.setdefault("share", 0.90)
    if not 0 < cfg["share"] <= 1:
        raise ValueError(f"share must be in (0, 1], got {cfg['share']}")
    cfg["origin"] = str(_day(cfg.get("origin", "1900-01-01")))
    cfg.setdefault("channel_cells", 2)
    cfg.setdefault("channel_min_depth", 2.0)
    cfg.setdefault("extend_days", 2)
    if cfg["extend_days"] < 0:
        raise ValueError("extend_days must be >= 0")
    if "wet_reference" in cfg:
        cfg["wet_reference"] = _resolve(base, cfg["wet_reference"])
    cfg.setdefault("carve_max_cells", 6)
    if cfg["carve_max_cells"] < 1:
        raise ValueError("carve_max_cells must be >= 1")
    _load_gauges(cfg, base)
    _load_temperature(cfg, base)
    review = cfg.setdefault("review", {})
    review.setdefault("zoom", [])
    review.setdefault("label_min_flow", 30.0)
    cfg["override"] = [
        _check_override(o, n, base) for n, o in enumerate(cfg.get("override", []))
    ]
    return cfg


def _load_gauges(cfg: dict, base: Path) -> None:
    gauges = cfg.setdefault("gauge", [])
    for g in gauges:
        _check_keys(g, GAUGE_KEYS, "[[gauge]]")
        missing = GAUGE_KEYS - set(g)
        if missing:
            raise ValueError(
                f"[[gauge]] {g.get('name', '?')}: missing {sorted(missing)}"
            )
        g["usgs"] = _resolve(base, g["usgs"])
        g["site"] = str(g["site"])


def _load_temperature(cfg: dict, base: Path) -> None:
    t = cfg["temperature"]
    _check_keys(t, TEMP_KEYS, "[temperature]")
    for key in ("series", "glacial_site", "non_glacial_site"):
        if key not in t:
            raise ValueError(f"[temperature]: missing {key}")
    t["series"] = _resolve(base, t["series"])
    t["own"] = {str(k): float(v) for k, v in t.get("own", {}).items()}
    t["glacial_site"], t["non_glacial_site"] = (
        str(t["glacial_site"]),
        str(t["non_glacial_site"]),
    )
    t.setdefault("glacial_fraction", 0.05)
    t.setdefault("salinity", 0.0)


def _check_one_of(table, keys: tuple, where: str) -> str:
    names = set(table) if isinstance(table, dict) else set()
    given = [k for k in keys if k in names]
    if len(given) != 1 or names - set(keys):
        raise ValueError(f"{where}: give exactly one of {list(keys)}")
    return given[0]


def _check_override(o: dict, n: int, base: Path) -> dict:
    """Static checks of one [[override]]: keys, required parts, self-contradiction."""
    where = f"[[override]] #{n + 1}"
    _check_keys(o, OVERRIDE_KEYS, where)
    if ("river" in o) == ("add" in o):
        raise ValueError(f"{where}: give exactly one of river or add")
    if not str(o.get("why", "")).strip():
        raise ValueError(f"{where}: needs a why")
    if o.get("drop") and set(o) & EFFECT_KEYS:
        raise ValueError(f"{where}: drop contradicts {sorted(set(o) & EFFECT_KEYS)}")
    for a, b in EXCLUSIVE:
        if a in o and b in o:
            raise ValueError(f"{where}: {a} contradicts {b}")
    if isinstance(o.get("channel"), list) and ("delta" in o or "mouths" in o):
        raise ValueError(f"{where}: exact channel cells contradict a split river")
    if "add" in o:
        _check_add(o, where)
    _check_override_values(o, where, base)
    return o


def _check_add(o: dict, where: str) -> None:
    need = {"name", "lat", "lon", "up_lat", "up_lon"}
    if not isinstance(o["add"], dict) or need - set(o["add"]):
        raise ValueError(f"{where}: add needs {sorted(need)}")
    if "flow" not in o:
        raise ValueError(f"{where}: add needs a flow")


def _check_series_spec(o: dict, key: str, kinds: tuple, where: str, base: Path) -> None:
    if key in o and _check_one_of(o[key], kinds, f"{where} {key}") == "file":
        o[key]["file"] = _resolve(base, o[key]["file"])


def _check_override_values(o: dict, where: str, base: Path) -> None:
    _check_series_spec(o, "flow", ("scale", "constant", "gauge", "file"), where, base)
    _check_series_spec(o, "temperature", ("constant", "gauge", "file"), where, base)
    if "coast" in o and set(o["coast"]) not in ({"lat", "lon"}, {"j", "i"}):
        raise ValueError(f"{where}: coast is {{lat, lon}} or {{j, i}}")
    if "delta" in o and set(o["delta"]) != {"lon", "lat"}:
        raise ValueError(f"{where}: delta is {{lon = [a, b], lat = [c, d]}}")
    for m in o.get("mouths", []):
        if {"name", "lat", "lon", "up_lat", "up_lon"} - set(m):
            raise ValueError(
                f"{where}: each mouth needs name, lat, lon, up_lat, up_lon"
            )
    ch = o.get("channel")
    if (
        ch is not None
        and not (isinstance(ch, int) and ch >= 0)
        and not isinstance(ch, list)
    ):
        raise ValueError(f"{where}: channel is a length >= 0 or a list of [j, i]")


# --- times and series ------------------------------------------------------------


def _noon(days: np.ndarray) -> np.ndarray:
    return days.astype("datetime64[s]") + np.timedelta64(12, "h")


def _glofas_midday(valid_time: np.ndarray) -> np.ndarray:
    """GloFAS records are the mean of the 24 h before their stamp: centre them (stamp - 12 h)."""
    return valid_time.astype("datetime64[s]") - np.timedelta64(12, "h")


def _usgs_time(date_text: str) -> np.datetime64:
    """USGS daily means are placed at noon of their day."""
    return np.datetime64(date_text[:10], "s") + np.timedelta64(12, "h")


def _interp(
    times: np.ndarray,
    values: np.ndarray,
    at: np.ndarray,
    what: str,
    extend_days: float = 0.0,
    held: dict | None = None,
) -> np.ndarray:
    """Linear interpolation of values(time[, ...]) onto `at`. A series ending (starting) at most
    extend_days short of `at` is held at its last (first) value and noted in `held`; more fails."""
    t = times.astype("datetime64[s]").astype(float)
    x = at.astype("datetime64[s]").astype(float)
    short = _days_short(t, x)
    if short > extend_days:
        first, last = (times.min(), times.max()) if len(t) else ("none", "none")
        raise ValueError(
            f"{what}: records {first} .. {last} do not cover {at.min()} .. {at.max()} "
            f"({short:g} days short; extend_days = {extend_days:g})"
        )
    if short > 0 and held is not None:
        held[what] = (
            f"series held: {what} covers {times.min()} .. {times.max()}, held at its end "
            f"value to cover {at.min()} .. {at.max()} ({short:g} day(s))"
        )
    if values.ndim == 1:
        return np.interp(x, t, values)
    flat = values.reshape(len(t), -1)
    out = np.stack([np.interp(x, t, flat[:, k]) for k in range(flat.shape[1])], axis=1)
    return out.reshape((len(x),) + values.shape[1:])


def _days_short(t: np.ndarray, x: np.ndarray) -> float:
    """Days by which records t [s] fall short of covering x [s] at either end."""
    if len(t) == 0:
        return math.inf
    return max(t.min() - x.min(), x.max() - t.max(), 0.0) / 86400.0


@dataclass
class _Series:
    name: str
    lat: float
    lon: float
    times: np.ndarray
    values: np.ndarray


def _read_usgs(path: Path) -> dict[str, _Series]:
    """{site: daily-mean series at noon} from a saved USGS NWIS daily-values JSON file."""
    data = json.loads(Path(path).read_text())
    out = {}
    for ts in data["value"]["timeSeries"]:
        option = ts["variable"]["options"]["option"][0].get("value")
        if option != "Mean":
            continue
        code = ts["variable"]["variableCode"][0]["value"]
        rows = [v for v in ts["values"][0]["value"] if float(v["value"]) > NO_DATA]
        values = np.array([float(v["value"]) for v in rows])
        if code == "00060":
            values = values * FT3_TO_M3
        si = ts["sourceInfo"]
        geo = si["geoLocation"]["geogLocation"]
        out[si["siteCode"][0]["value"]] = _Series(
            si["siteName"], float(geo["latitude"]), float(geo["longitude"]),
            np.array([_usgs_time(v["dateTime"]) for v in rows]), values,
        )  # fmt: skip
    return out


def _read_csv_series(path: Path, column: str) -> _Series:
    """A `date,<column>` CSV of daily means, placed at noon."""
    with open(path, newline="") as f:
        rows = list(csv.DictReader(f))
    if not rows or set(rows[0]) != {"date", column}:
        raise ValueError(f"{path}: expected the columns date,{column}")
    times = np.array([_usgs_time(r["date"]) for r in rows])
    return _Series(
        Path(path).name, 0.0, 0.0, times, np.array([float(r[column]) for r in rows])
    )


# --- inputs --------------------------------------------------------------------------


@dataclass
class _World:
    """Everything read from the inputs, on the common daily axis `days` (noon)."""

    days: np.ndarray
    run: np.ndarray  # bool over days: start..end
    sel: np.ndarray  # bool over days: select_period
    ldd: np.ndarray
    up: np.ndarray  # upstream area [km2]
    glat: np.ndarray
    glon: np.ndarray  # -180..180
    q: np.ndarray  # GloFAS discharge on days (day, row, col) [m3/s]
    lon: np.ndarray  # model rho
    lat: np.ndarray
    mask: np.ndarray
    h: np.ndarray
    flows: dict[str, _Series]
    temps: dict[str, _Series]
    glacier: tuple[np.ndarray, np.ndarray, np.ndarray]  # lat, lon, basin fraction
    extend: float = 0.0  # extend_days
    held: dict = field(
        default_factory=dict
    )  # series held past their ends: review items

    def on_days(self, series: "_Series", what: str) -> np.ndarray:
        return _interp(
            series.times, series.values, self.days, what, self.extend, self.held
        )


def _window(axis: np.ndarray, want: np.ndarray, name: str) -> slice:
    k = int(np.abs(axis - want[0]).argmin())
    part = axis[k : k + len(want)]
    if len(part) != len(want) or not np.allclose(part, want, rtol=0, atol=1e-4):
        raise ValueError(
            f"the GloFAS discharge {name} grid is not part of the drainage map's"
        )
    return slice(k, k + len(want))


def _read_glofas(cfg: dict, days: np.ndarray, held: dict):
    with xr.open_dataset(cfg["glofas"]) as ds:
        glat = ds["latitude"].values.astype(float)
        glon = (ds["longitude"].values.astype(float) + 180) % 360 - 180
        times = _glofas_midday(ds["valid_time"].values)
        raw = ds["avg_dis"].values.astype(float)
    q = _interp(times, raw, days, "GloFAS discharge", cfg["extend_days"], held)
    with xr.open_dataset(cfg["ldd"]) as ds:
        rows, cols = (
            _window(ds["lat"].values, glat, "latitude"),
            _window(ds["lon"].values, glon, "longitude"),
        )
        ldd = ds["ldd"].values[rows, cols].astype(float)
    with xr.open_dataset(cfg["uparea"]) as ds:
        rows = _window(ds["latitude"].values, glat, "latitude")
        cols = _window(ds["longitude"].values, glon, "longitude")
        up = ds["uparea"].values[rows, cols].astype(float) / 1e6
    return ldd, up, glat, glon, q


def _read_grid(path: Path):
    with netCDF4.Dataset(path) as g:
        g.set_auto_mask(False)
        lon = (np.asarray(g["lon_rho"][:], float) + 180) % 360 - 180
        lat = np.asarray(g["lat_rho"][:], float)
        mask = np.asarray(g["mask_rho"][:], float) > 0.5
        h = np.asarray(g["h"][:], float)
    return lon, lat, mask, h


def _read_inputs(cfg: dict) -> _World:
    first = min(cfg["start"], cfg["select_period"][0])
    last = max(cfg["end"], cfg["select_period"][1])
    days = _noon(np.arange(first, last + np.timedelta64(1, "D")))
    day = days.astype("datetime64[D]")
    run = (day >= cfg["start"]) & (day <= cfg["end"])
    sel = (day >= cfg["select_period"][0]) & (day <= cfg["select_period"][1])
    held: dict = {}
    ldd, up, glat, glon, q = _read_glofas(cfg, days, held)
    lon, lat, mask, h = _read_grid(cfg["grid"])
    flows = {}
    for g in cfg["gauge"]:
        flows.update(_read_usgs(g["usgs"]))
    temps = _read_usgs(cfg["temperature"]["series"])
    with xr.open_dataset(cfg["glacier"]) as ds:
        glacier = (
            ds["lat"].values,
            ds["lon"].values,
            ds["basin_glacier_frac"].values.astype(float),
        )
    w = _World(days, run, sel, ldd, up, glat, glon, q, lon, lat, mask, h, flows, temps,
               glacier, cfg["extend_days"], held)  # fmt: skip
    _check_coverage(cfg, w)
    return w


def _check_coverage(cfg: dict, w: _World) -> None:
    """Behaviour 1: every configured gauge series covers the records (start..end, select_period)."""
    for g in cfg["gauge"]:
        _site_series(w.flows, g["site"], w, f"gauge {g['name']}")
    t = cfg["temperature"]
    for site in [t["glacial_site"], t["non_glacial_site"], *t["own"]]:
        _site_series(w.temps, site, w, "[temperature]")


# --- rivers ------------------------------------------------------------------------


def _river_id(lat: float, lon: float, prefix: str = "R") -> str:
    """Stable river ID from its GloFAS end cell, e.g. R60.475N144.775W."""
    ns = "N" if lat >= 0 else "S"
    ew = "W" if lon < 0 else "E"
    return f"{prefix}{abs(lat):.3f}{ns}{abs(lon):.3f}{ew}"


def _downstream(ldd: np.ndarray, r: int, c: int) -> tuple[int, int]:
    """Follow the drainage from (r, c) to its river end (ldd 5) or the map's edge."""
    rows, cols = ldd.shape
    for _ in range(ldd.size):
        d = ldd[r, c]
        if np.isnan(d) or int(d) == 5:
            return r, c
        dr, dc = STEP[int(d)]
        if not (0 <= r + dr < rows and 0 <= c + dc < cols):
            return r, c
        r, c = r + dr, c + dc
    raise ValueError(f"drainage loop at GloFAS cell {r}, {c}")


def _inflow(ldd: np.ndarray, up: np.ndarray, r: int, c: int) -> tuple[int, int] | None:
    """The neighbour draining into (r, c) with the largest upstream area."""
    best = None
    for d, (dr, dc) in STEP.items():
        y, x = r - dr, c - dc
        if not (0 <= y < ldd.shape[0] and 0 <= x < ldd.shape[1]):
            continue
        if (
            np.isfinite(ldd[y, x])
            and int(ldd[y, x]) == d
            and (best is None or up[y, x] > up[best])
        ):
            best = (y, x)
    return best


def _upstream(w: _World, r: int, c: int) -> tuple[tuple[float, float], list]:
    """Point ~UPSTREAM_KM up the GloFAS course (largest inflow at each step), and the course."""
    path, dist = [(r, c)], 0.0
    while dist < UPSTREAM_KM:
        nxt = _inflow(w.ldd, w.up, r, c)
        if nxt is None:
            break
        dlat = w.glat[nxt[0]] - w.glat[r]
        dlon = (w.glon[nxt[1]] - w.glon[c]) * math.cos(math.radians(w.glat[r]))
        dist += KM_PER_DEG * math.hypot(dlat, dlon)
        r, c = nxt
        path.append(nxt)
    trace = [(float(w.glat[y]), float(w.glon[x])) for y, x in path]
    return trace[-1], trace


def _glacier_at(w: _World, lat: float, lon: float) -> float:
    glat, glon, frac = w.glacier
    v = frac[int(np.abs(glat - lat).argmin()), int(np.abs(glon - lon).argmin())]
    return float(np.nan_to_num(v))


def _find_rivers(w: _World) -> list[_River]:
    """River ends (ldd 5) inside the grid's box with mean flow >= MIN_FLOW, largest first."""
    box_lat = (w.lat.min(), w.lat.max())
    box_lon = (w.lon.min(), w.lon.max())
    rivers = []
    for r, c in np.argwhere(w.ldd == 5):
        la, lo = float(w.glat[r]), float(w.glon[c])
        if not (box_lat[0] <= la <= box_lat[1] and box_lon[0] <= lo <= box_lon[1]):
            continue
        series = np.nan_to_num(w.q[:, r, c])
        mean = float(series[w.sel].mean())
        if mean < MIN_FLOW:
            continue
        upt, trace = _upstream(w, r, c)
        rivers.append(_River(_river_id(la, lo), la, lo, series, series.copy(), mean, upt, trace,
                             cell=(int(r), int(c)), glacier=_glacier_at(w, la, lo)))  # fmt: skip
    rivers.sort(key=lambda x: -x.rank_flow)
    return rivers


def _share_cut(flows: list[float], share: float) -> int:
    """Number of the largest flows (sorted descending) that together reach `share` of the total."""
    total = sum(flows)
    if total <= 0:
        return 0
    cum = np.cumsum(flows)
    return int(np.searchsorted(cum, share * total * (1 - 1e-12)) + 1)


def _match_area(
    w: _World, lat: float, lon: float, area: float, what: str
) -> tuple[int, int]:
    """End cell of the GloFAS pixel within GAUGE_WINDOW of (lat, lon) whose upstream area is closest."""
    r0, c0 = int(np.abs(w.glat - lat).argmin()), int(np.abs(w.glon - lon).argmin())
    r1, c1 = max(r0 - GAUGE_WINDOW, 0), max(c0 - GAUGE_WINDOW, 0)
    win = w.up[r1 : r0 + GAUGE_WINDOW + 1, c1 : c0 + GAUGE_WINDOW + 1]
    if not np.isfinite(win).any():
        raise ValueError(f"{what}: no GloFAS river within {GAUGE_WINDOW} pixels")
    a, b = np.unravel_index(
        np.nanargmin(np.abs(np.nan_to_num(win, nan=1e12) - area)), win.shape
    )
    found = float(win[a, b])
    if abs(found - area) > AREA_TOLERANCE * area:
        raise ValueError(f"{what}: closest GloFAS drainage area {found:.0f} km2 differs from "
                         f"{area:.0f} km2 by more than {AREA_TOLERANCE:.0%}")  # fmt: skip
    return _downstream(w.ldd, r1 + int(a), c1 + int(b))


def _site_series(
    store: dict[str, _Series], site: str, w: _World, what: str
) -> np.ndarray:
    if site not in store:
        raise ValueError(f"{what}: site {site} not in the USGS files")
    s = store[site]
    return w.on_days(s, f"USGS {site} ({s.name})")


def _apply_gauges(
    cfg: dict, w: _World, found: list[_River], kept: list[_River]
) -> None:
    """Behaviour 3: gauge series replace GloFAS for the river each gauge matches; same end cell adds."""
    by_cell = {r.cell: r for r in found}
    kept_ids = {r.id for r in kept} | _ids_with(cfg, "keep")
    replaced = set()
    for g in cfg["gauge"]:
        what = f"gauge {g['name']} ({g['site']})"
        end = _match_area(w, g["lat"], g["lon"], g["area_km2"], what)
        river = by_cell.get(end)
        if river is None or river.id not in kept_ids:
            rid = _river_id(w.glat[end[0]], w.glon[end[1]])
            raise ValueError(f"{what} matches {rid}, which is not a selected river "
                             f"(add an override keep = true if it should be)")  # fmt: skip
        series = _site_series(w.flows, g["site"], w, what)
        river.flow = series if river.id not in replaced else river.flow + series
        river.name = (
            g["name"] if river.id not in replaced else f"{river.name}+{g['name']}"
        )
        river.gauges.append(g["site"])
        replaced.add(river.id)


def _ids_with(cfg: dict, key: str) -> set[str]:
    return {o["river"] for o in cfg["override"] if "river" in o and o.get(key)}


# --- overrides ---------------------------------------------------------------------


def _added_river(o: dict, w: _World) -> _River:
    a = o["add"]
    zero = np.zeros(len(w.days))
    rid = _river_id(a["lat"], a["lon"], prefix="A")
    trace = [
        (float(a["lat"]), float(a["lon"])),
        (float(a["up_lat"]), float(a["up_lon"])),
    ]
    return _River(rid, float(a["lat"]), float(a["lon"]), zero, zero.copy(), 0.0, trace[1], trace,
                  name=str(a["name"]), glacier=_glacier_at(w, a["lat"], a["lon"]))  # fmt: skip


def _check_override_ids(cfg: dict, found: dict[str, _River]) -> None:
    """Unknown IDs and contradictions across entries stop the run."""
    dropped = _ids_with(cfg, "drop")
    for n, o in enumerate(cfg["override"]):
        where = f"[[override]] #{n + 1}"
        rid = o.get("river")
        if rid is not None and rid not in found:
            raise ValueError(
                f"{where}: no river {rid} (IDs are in sources.csv / the review maps)"
            )
        if rid in dropped and not o.get("drop"):
            raise ValueError(f"{where}: {rid} is dropped by another override")
        target = o.get("merge_into")
        if target is not None and (
            target not in found or target in dropped or target == rid
        ):
            raise ValueError(
                f"{where}: merge_into {target} is not a river that is kept"
            )


def _flow_override(spec: dict, river: _River, w: _World) -> None:
    if "scale" in spec:
        river.flow = river.flow * float(spec["scale"])
    elif "constant" in spec:
        river.flow = np.full(len(w.days), float(spec["constant"]))
    elif "gauge" in spec:
        river.flow = _site_series(w.flows, str(spec["gauge"]), w, f"{river.id} flow")
    else:
        s = _read_csv_series(spec["file"], "m3s")
        river.flow = w.on_days(s, f"{river.id} flow file {s.name}")


def _temp_override(spec: dict, river: _River, w: _World) -> None:
    if "constant" in spec:
        river.temp = np.full(len(w.days), float(spec["constant"]))
        river.temp_from = "override (constant)"
    elif "gauge" in spec:
        site = str(spec["gauge"])
        river.temp = _site_series(w.temps, site, w, f"{river.id} temperature")
        river.temp_from = f"override (gauge {site})"
    else:
        s = _read_csv_series(spec["file"], "C")
        river.temp = w.on_days(s, f"{river.id} temperature file {s.name}")
        river.temp_from = f"override (file {s.name})"


def _apply_override(o: dict, river: _River, w: _World) -> None:
    if "flow" in o:
        _flow_override(o["flow"], river, w)
    if "temperature" in o:
        _temp_override(o["temperature"], river, w)
    for key in ("coast", "channel", "delta", "mouths", "merge_into"):
        if key in o:
            setattr(river, key, o[key])
    _check_river_combination(river)
    keys = sorted(k for k in o if k not in ("river", "add", "why"))
    river.overrides.append(f"{', '.join(keys)}: {o['why']}")


def _check_river_combination(river: _River) -> None:
    for a, b in EXCLUSIVE:
        if getattr(river, a) is not None and getattr(river, b) is not None:
            raise ValueError(f"overrides on {river.id}: {a} contradicts {b}")


def _apply_overrides(
    cfg: dict, w: _World, found: list[_River], kept: list[_River]
) -> list[_River]:
    """Behaviour 4: overrides in config order; returns the rivers kept afterwards."""
    by_id = {r.id: r for r in found}
    _check_override_ids(cfg, by_id)
    keep = [r.id for r in kept]
    for o in cfg["override"]:
        if "add" in o:
            river = _added_river(o, w)
            by_id[river.id] = river
            keep.append(river.id)
        else:
            river = by_id[o["river"]]
        if o.get("drop"):
            keep = [k for k in keep if k != river.id]
            river.overrides.append(f"drop: {o['why']}")
            continue
        if o.get("keep") and river.id not in keep:
            keep.append(river.id)
        _apply_override(o, river, w)
    return [by_id[k] for k in keep]


# --- placement ----------------------------------------------------------------------


@dataclass
class _Coast:
    """Model coastal cells (water with land directly N, S, E or W) and a nearest-cell search."""

    mask: np.ndarray
    cells: np.ndarray
    tree: cKDTree
    coslat: float

    @classmethod
    def from_mask(cls, wet: np.ndarray, lon: np.ndarray, lat: np.ndarray) -> "_Coast":
        cross = np.array([[0, 1, 0], [1, 1, 1], [0, 1, 0]], bool)
        mask = wet & binary_dilation(~wet, structure=cross)
        cells = np.argwhere(mask)
        if len(cells) == 0:
            raise ValueError("the grid has no coastal water cell")
        coslat = math.cos(math.radians(float(lat.mean())))
        xy = np.column_stack([lon[mask] * KM_PER_DEG * coslat, lat[mask] * KM_PER_DEG])
        return cls(mask, cells, cKDTree(xy), coslat)

    def nearest(self, lat: float, lon: float) -> tuple[tuple[int, int], float]:
        d, k = self.tree.query([lon * KM_PER_DEG * self.coslat, lat * KM_PER_DEG])
        return (int(self.cells[k][0]), int(self.cells[k][1])), float(d)


def _split(river: _River, coast: _Coast, w: _World) -> list[_Part]:
    """A kept river as parts: one, or one per delta cell, or one per mouth."""
    if river.delta is not None:
        return _delta_parts(river, coast, w)
    if river.mouths is not None:
        return _mouth_parts(river, w)
    part = _Part(river, river.name or river.id, river.lat, river.lon, river.flow, river.glofas,
                 river.up, river.trace)  # fmt: skip
    if river.coast is not None:
        part.cell = _coast_cell(river.coast, coast, river.id)
    return [part]


def _coast_cell(spec: dict, coast: _Coast, rid: str) -> tuple[int, int]:
    if "lat" in spec:
        return coast.nearest(float(spec["lat"]), float(spec["lon"]))[0]
    cell = (int(spec["j"]), int(spec["i"]))
    inside = 0 <= cell[0] < coast.mask.shape[0] and 0 <= cell[1] < coast.mask.shape[1]
    if not inside or not coast.mask[cell]:
        raise ValueError(
            f"override coast for {rid}: cell {cell} is not a coastal water cell"
        )
    return cell


def _delta_parts(river: _River, coast: _Coast, w: _World) -> list[_Part]:
    (lo0, lo1), (la0, la1) = sorted(river.delta["lon"]), sorted(river.delta["lat"])
    cells = [(int(j), int(i)) for j, i in coast.cells
             if lo0 <= w.lon[j, i] <= lo1 and la0 <= w.lat[j, i] <= la1]  # fmt: skip
    if not cells:
        raise ValueError(
            f"delta of {river.id}: no coastal cell in lon {lo0}..{lo1}, lat {la0}..{la1}"
        )
    n = len(cells)
    base = river.name or river.id
    return [_Part(river, f"{base} {k + 1}/{n}", float(w.lat[c]), float(w.lon[c]), river.flow / n,
                  river.glofas / n, river.up, river.trace, cell=c)
            for k, c in enumerate(cells)]  # fmt: skip


def _drop_faceless_delta_cells(parts: list[_Part], wet: np.ndarray) -> list[_Part]:
    """Every source cell needs a land 4-neighbour of its own for its face (Behaviour 6). Match
    the coastal cells of all parts to distinct land cells (largest matching; cells holding any
    non-delta part first, and those stay matched). A cell holding only delta parts that is left
    out (e.g. two cells at a concave corner sharing one land cell) is dropped, and each such
    delta's flow is spread again over its remaining cells. Nothing changes when all match."""
    ny, nx = wet.shape

    def lands(c):
        return [(c[0] + dj, c[1] + di) for dj, di in FOUR
                if 0 <= c[0] + dj < ny and 0 <= c[1] + di < nx and not wet[c[0] + dj, c[1] + di]]  # fmt: skip

    cells = list(dict.fromkeys(p.cell for p in parts))
    delta_only = {c for c in cells
                  if all(p.river.delta is not None for p in parts if p.cell == c)}  # fmt: skip
    owner: dict = {}

    def assign(c, seen) -> bool:
        for f in lands(c):
            if f in seen:
                continue
            seen.add(f)
            if f not in owner or assign(owner[f], seen):
                owner[f] = c
                return True
        return False

    for c in [c for c in cells if c not in delta_only] + [
        c for c in cells if c in delta_only
    ]:
        assign(c, set())
    matched = set(owner.values())
    drop = {c for c in delta_only if c not in matched}
    if not drop:
        return parts
    kept = [p for p in parts if p.cell not in drop]
    for river in {id(p.river): p.river for p in parts if p.cell in drop}.values():
        mine = [p for p in kept if p.river is river]
        if not mine:
            raise ValueError(
                f"delta of {river.id}: no cell with a land face of its own"
            )
        n, base = len(mine), river.name or river.id
        for k, p in enumerate(mine):
            p.name, p.flow, p.glofas = (
                f"{base} {k + 1}/{n}",
                river.flow / n,
                river.glofas / n,
            )
    return kept


def _mouth_parts(river: _River, w: _World) -> list[_Part]:
    """Mouths: flows from their gauges, else GloFAS split evenly; GloFAS shared like the flows."""
    n = len(river.mouths)
    flows, sites = [], []
    for m in river.mouths:
        site = str(m["gauge"]) if "gauge" in m else None
        what = f"mouth {m['name']} of {river.id}"
        flows.append(_site_series(w.flows, site, w, what) if site else river.glofas / n)
        sites.append(site)
    total = sum(float(f[w.sel].mean()) for f in flows)
    parts = []
    for m, f, site in zip(river.mouths, flows, sites):
        frac = float(f[w.sel].mean()) / total if total > 0 else 1.0 / n
        trace = [
            (float(m["lat"]), float(m["lon"])),
            (float(m["up_lat"]), float(m["up_lon"])),
        ]
        parts.append(_Part(river, str(m["name"]), trace[0][0], trace[0][1], f, river.glofas * frac,
                           trace[1], trace, site=site))  # fmt: skip
    return parts


def _place(rivers: list[_River], coast: _Coast, w: _World) -> list[_Part]:
    """Behaviour 5: every part gets a coastal cell; merged rivers go to their target's cell."""
    parts, first = [], {}
    merged = [r for r in rivers if r.merge_into is not None]
    for river in (r for r in rivers if r.merge_into is None):
        for p in _split(river, coast, w):
            p.cell = p.cell or coast.nearest(p.lat, p.lon)[0]
            p.km = _km(p, w)
            parts.append(p)
            first.setdefault(river.id, p)
    for river in merged:
        if river.merge_into not in first:
            raise ValueError(
                f"merge_into {river.merge_into} (from {river.id}) is not a kept river"
            )
        p = _split(river, coast, w)[0]
        p.cell = first[river.merge_into].cell
        p.km = _km(p, w)
        parts.append(p)
    return parts


def _km(p: _Part, w: _World) -> float:
    j, i = p.cell
    dlat = w.lat[j, i] - p.lat
    dlon = (w.lon[j, i] - p.lon) * math.cos(math.radians(p.lat))
    return KM_PER_DEG * math.hypot(dlat, dlon)


# --- temperature ---------------------------------------------------------------------


def _own_sites(cfg: dict, w: _World, found: list[_River]) -> dict[str, str]:
    """{river id: own temperature site}, matched by drainage area like the gauges."""
    by_cell = {r.cell: r.id for r in found}
    out = {}
    for site, area in cfg["temperature"]["own"].items():
        if site not in w.temps:
            raise ValueError(
                f"[temperature] own: site {site} not in {cfg['temperature']['series']}"
            )
        s = w.temps[site]
        end = _match_area(w, s.lat, s.lon, area, f"temperature gauge {site}")
        if end in by_cell:
            out[by_cell[end]] = site
    return out


def _part_temperature(p: _Part, own: dict[str, str], cfg: dict, w: _World):
    """Behaviour 8: own gauge, else glacial / non-glacial series by basin glacier fraction."""
    t = cfg["temperature"]
    r = p.river
    if r.temp is not None:
        return r.temp, r.temp_from
    site = own.get(r.id)
    if r.mouths is not None and site not in (None, p.site):
        mouth_sites = {str(m.get("gauge")) for m in r.mouths}
        site = (
            None if site in mouth_sites else site
        )  # the own gauge belongs to another mouth
    if site is not None:
        return _site_series(w.temps, site, w, "own temperature"), f"own gauge ({site})"
    if r.glacier >= t["glacial_fraction"]:
        site, label = t["glacial_site"], "glacial"
    else:
        site, label = t["non_glacial_site"], "non-glacial"
    return _site_series(w.temps, site, w, f"{label} temperature"), f"{label} ({site})"


# --- sources and channels -------------------------------------------------------------


def _group(parts: list[_Part], w: _World) -> list[_Source]:
    """Parts sharing a coastal cell become one source; flows add, temperature flow-weighted."""
    cells: dict[tuple[int, int], list[_Part]] = {}
    for p in parts:
        cells.setdefault(p.cell, []).append(p)
    sources = []
    for cell, ps in cells.items():
        ps.sort(key=lambda p: -float(p.flow[w.sel].mean()))
        flow = np.sum([p.flow for p in ps], axis=0)
        heat = np.sum([p.flow * p.temp for p in ps], axis=0)
        plain = np.mean([p.temp for p in ps], axis=0)
        temp = np.where(flow > 0, heat / np.where(flow > 0, flow, 1.0), plain)
        weights = np.array([max(float(p.flow[w.sel].mean()), 0.0) for p in ps])
        glac = np.array([p.river.glacier for p in ps])
        glacier = (
            float((weights * glac).sum() / weights.sum())
            if weights.sum() > 0
            else float(glac.mean())
        )
        glofas = np.sum([p.glofas for p in ps], axis=0)
        sources.append(_Source(cell, ps, flow, glofas, temp, glacier))
    sources.sort(key=lambda s: -float(s.flow[w.sel].mean()))
    return sources


@dataclass
class _Land:
    """What a channel may cut into (Behaviour 6): original water, cut channels, open edges,
    reserved land faces (cell -> owning source) and cells kept land beyond channel heads."""

    base: np.ndarray  # original model water
    wet: np.ndarray  # original water + channels cut so far
    open_edges: dict[str, bool]
    reserved: dict = field(default_factory=dict)
    kept: set = field(default_factory=set)

    @classmethod
    def from_mask(cls, wet: np.ndarray) -> "_Land":
        edges = {
            "S": wet[0].any(),
            "N": wet[-1].any(),
            "W": wet[:, 0].any(),
            "E": wet[:, -1].any(),
        }
        return cls(wet.copy(), wet.copy(), edges)

    def near_open_edge(self, j: int, i: int) -> bool:
        ny, nx = self.wet.shape
        e = self.open_edges
        return ((e["S"] and j < EDGE_CELLS) or (e["N"] and j > ny - 1 - EDGE_CELLS)
                or (e["W"] and i < EDGE_CELLS) or (e["E"] and i > nx - 1 - EDGE_CELLS))  # fmt: skip

    def touches_other_water(self, j: int, i: int, coastal: tuple[int, int]) -> bool:
        """Touches original model water outside the coastal cell's 3 x 3 (channels don't count)."""
        ny, nx = self.base.shape
        for dj, di in FOUR:
            y, x = j + dj, i + di
            inside = 0 <= y < ny and 0 <= x < nx
            far = abs(y - coastal[0]) > 1 or abs(x - coastal[1]) > 1
            if inside and far and self.base[y, x]:
                return True
        return False

    def can_cut(self, j: int, i: int, coastal, path: list, owner=None) -> bool:
        """A channel cell: interior land, not another source's reserved cell, not kept land,
        off open edges, touching no original water outside the coastal cell's 3 x 3."""
        ny, nx = self.wet.shape
        if not (1 <= j <= ny - 2 and 1 <= i <= nx - 2):
            return False
        if self.wet[j, i] or (j, i) in path or (j, i) in self.kept:
            return False
        if self.reserved.get((j, i), owner) != owner:
            return False
        return not self.near_open_edge(j, i) and not self.touches_other_water(
            j, i, coastal
        )


def _towards(frm, to, target, lon, lat, coslat) -> float:
    """Cosine between the step frm -> to and the direction frm -> target (lat, lon)."""
    vx = (lon[to] - lon[frm]) * coslat
    vy = lat[to] - lat[frm]
    tx = (target[1] - lon[frm]) * coslat
    ty = target[0] - lat[frm]
    return (vx * tx + vy * ty) / (math.hypot(vx, vy) * max(math.hypot(tx, ty), 1e-9))


def _channel(
    cell, target, n: int, land: _Land, lon, lat, coslat, owner=None
) -> list[tuple[int, int]]:
    """Up to n land cells from the coastal cell, each the 4-neighbour pointing most towards
    target; stops early where no cell may be cut. With an owner, the first cell must be its
    reserved land face."""
    path, here = [], cell
    for _ in range(n):
        best, score = None, -2.0
        for dj, di in FOUR:
            y, x = here[0] + dj, here[1] + di
            first_ok = owner is None or path or land.reserved.get((y, x)) == owner
            if not first_ok or not land.can_cut(y, x, cell, path, owner):
                continue
            s = _towards(here, (y, x), target, lon, lat, coslat)
            if s > score:
                best, score = (y, x), s
        if best is None:
            break
        path.append(best)
        here = best
    return path


def _exact_channel(cells: list, cell, land: _Land, owner) -> list[tuple[int, int]]:
    """Channel override with exact cells: land, connected, not touching other water, off open edges."""
    path, prev = [], cell
    for c in cells:
        c = (int(c[0]), int(c[1]))
        if abs(c[0] - prev[0]) + abs(c[1] - prev[1]) != 1:
            raise ValueError(f"channel cell {c} is not next to {prev} (N, S, E or W)")
        if not land.can_cut(c[0], c[1], cell, path, owner):
            raise ValueError(f"channel cell {c} is not land free to cut (water, edge, or touches "
                             f"other water)")  # fmt: skip
        path.append(c)
        prev = c
    return path


def _face(head: tuple[int, int], beyond: tuple[int, int]) -> tuple[int, int, int, int]:
    """(Isrc, Jsrc, Dsrc, qbardir) of the face between water cell `head` and land cell `beyond`,
    flow from the land into the water. Cells are (j, i) on the rho grid."""
    dj, di = beyond[0] - head[0], beyond[1] - head[1]
    if abs(dj) + abs(di) != 1:
        raise ValueError(f"cells {head} and {beyond} do not share a face")
    if di:
        return max(head[1], beyond[1]), head[0], 0, -di
    return head[1], max(head[0], beyond[0]), 1, -dj


def _face_options(cell, spec, land: _Land) -> list[tuple[int, int]]:
    """Free land faces of a coastal cell: its land 4-neighbours (or the first exact channel cell)
    that no other source has reserved."""
    ny, nx = land.wet.shape
    if isinstance(spec, list) and spec:
        options = [(int(spec[0][0]), int(spec[0][1]))]
    else:
        options = [(cell[0] + dj, cell[1] + di) for dj, di in FOUR]
    options = [c for c in options if 0 <= c[0] < ny and 0 <= c[1] < nx]
    return [c for c in options if not land.base[c] and c not in land.reserved]


def _reserve(
    s: _Source, owner: int, spec, land: _Land, w: _World, coslat: float, others=()
) -> None:
    """Reserve the source's land face: the land 4-neighbour of its coastal cell pointing most
    up-river (or the first exact channel cell), not already reserved by another source.
    If every land face is taken (a concave corner of a delta row: two coastal cells share one
    land cell), a source holding one of them that has another free face moves there and frees it
    (`others`: (source, spec) by owner, of the sources already reserved)."""
    options = _face_options(s.cell, spec, land)
    if not options and not isinstance(spec, list):
        options = _free_by_moving(s.cell, land, w, coslat, others)
    if not options:
        raise ValueError(
            f"source {s.main.river.id} ({s.main.name}) at {s.cell}: no free land face to "
            "reserve (no land neighbour, or all reserved by other sources)"
        )
    land.reserved[
        max(options, key=lambda c: _towards(s.cell, c, s.main.up, w.lon, w.lat, coslat))
    ] = owner


def _free_by_moving(
    cell, land: _Land, w: _World, coslat: float, others, seen=None
) -> list:
    """Land 4-neighbours of `cell` freed by moving their owner to another free face of its own,
    best up-river first; if it has none, by freeing one of its land neighbours the same way
    (a chain of moves, each cell visited once)."""
    seen = set() if seen is None else seen
    ny, nx = land.wet.shape
    for dj, di in FOUR:
        c = (cell[0] + dj, cell[1] + di)
        if (
            not (0 <= c[0] < ny and 0 <= c[1] < nx)
            or land.base[c]
            or c not in land.reserved
            or c in seen
        ):
            continue
        seen.add(c)
        o = land.reserved[c]
        src, spec = others[o]
        if isinstance(spec, list):
            continue
        alt = _face_options(src.cell, spec, land)
        if not alt:
            alt = _free_by_moving(src.cell, land, w, coslat, others, seen)
        if alt:
            best = max(
                alt,
                key=lambda a: _towards(src.cell, a, src.main.up, w.lon, w.lat, coslat),
            )
            del land.reserved[c]
            land.reserved[best] = o
            return [c]
    return []


def _beyond(cell, channel: list) -> tuple[int, int]:
    """The land cell past the channel's head on its line."""
    head = channel[-1]
    prev = channel[-2] if len(channel) > 1 else cell
    return 2 * head[0] - prev[0], 2 * head[1] - prev[1]


def _open_face(s: _Source, owner: int, land: _Land) -> tuple[int, int]:
    """Shorten the channel until the cell beyond its head is land; returns that cell."""
    while s.channel:
        beyond = _beyond(s.cell, s.channel)
        if not land.wet[beyond]:
            return beyond
        s.channel.pop()
    return next(c for c, o in land.reserved.items() if o == owner)


def _channel_spec(s: _Source, default: int):
    for p in s.parts:
        if p.river.channel is not None:
            return p.river.channel
    return default


def _cut_channels(
    sources: list[_Source], cfg: dict, w: _World, coast: _Coast
) -> np.ndarray:
    """Behaviour 6-7: reserve every source's land face, then cut channels largest first and set
    the faces; returns the new wet mask."""
    land = _Land.from_mask(w.mask)
    specs = [_channel_spec(s, cfg["channel_cells"]) for s in sources]
    others = list(zip(sources, specs))
    for k, (s, spec) in enumerate(others):
        _reserve(s, k, spec, land, w, coast.coslat, others)
    for k, (s, spec) in enumerate(zip(sources, specs)):
        if isinstance(spec, list):
            s.channel, s.want = _exact_channel(spec, s.cell, land, k), len(spec)
        else:
            s.want = int(spec)
            s.channel = _channel(
                s.cell, s.main.up, s.want, land, w.lon, w.lat, coast.coslat, owner=k
            )
        cut = list(s.channel)
        beyond = _open_face(s, k, land)
        if isinstance(spec, list) and s.channel != cut:
            raise ValueError(
                f"exact channel of {s.main.river.id}: the cell past its head is water"
            )
        for c in s.channel:
            land.wet[c] = True
        land.kept.add(beyond)
        s.face = _face(s.head, beyond)
    return land.wet


def _always_wet(
    path: Path, mask: np.ndarray, h: np.ndarray, depth: float
) -> np.ndarray:
    """Model water cells wet in every record of a reference run's sea level (`zeta`) whose bottom
    is at least `depth` below mean sea level (a perched pond on a flat is not open water)."""
    with netCDF4.Dataset(path) as nc:
        nc.set_auto_mask(False)
        if "zeta" not in nc.variables:
            raise ValueError(f"wet_reference {path.name} has no zeta")
        z = nc["zeta"]
        if z.ndim != 3 or z.shape[1:] != mask.shape:
            raise ValueError(
                f"wet_reference {path.name}: zeta is {z.shape}, grid is {mask.shape}"
            )
        wet = mask.copy()
        for k in range(0, z.shape[0], 48):
            a = np.asarray(z[k : k + 48], float)
            wet &= ~((a < DRY_BELOW) | ~np.isfinite(a)).any(axis=0)
    return wet & (h >= depth)


def _nearest_wet(cell, mask: np.ndarray, wet: np.ndarray, h: np.ndarray, most: int):
    """Shortest N/S/E/W path through model water from `cell` to an always-wet cell (ties: the
    deepest); returns (path from `cell`, without the wet cell; the wet cell) or None beyond `most`."""
    ny, nx = mask.shape
    prev = {cell: None}
    ring = [cell]
    for _ in range(most):
        nxt = []
        for c in ring:
            for dj, di in FOUR:
                y, x = c[0] + dj, c[1] + di
                if 0 <= y < ny and 0 <= x < nx and mask[y, x] and (y, x) not in prev:
                    prev[(y, x)] = c
                    nxt.append((y, x))
        hits = [c for c in nxt if wet[c]]
        if hits:
            target = max(hits, key=lambda c: (h[c], -c[0], -c[1]))
            path, c = [], prev[target]
            while c is not None:
                path.append(c)
                c = prev[c]
            return path[::-1], target
        ring = nxt
    return None


def _carve(sources: list[_Source], cfg: dict, w: _World) -> None:
    """Behaviour 6a: a source whose coastal cell dries in the reference run gets its coastal cell
    and the water cells on to the nearest always-wet cell deepened to that cell's depth."""
    if "wet_reference" not in cfg:
        return
    wet = _always_wet(cfg["wet_reference"], w.mask, w.h, cfg["channel_min_depth"])
    for s in sources:
        if wet[s.cell]:
            continue
        found = _nearest_wet(s.cell, w.mask, wet, w.h, cfg["carve_max_cells"])
        if found is None:
            raise ValueError(
                f"source {s.main.river.id} ({s.main.name}) at {s.cell}: no always-wet cell within "
                f"{cfg['carve_max_cells']} cells (carve_max_cells) in the wet_reference run"
            )
        s.carve, s.carve_to = found
        s.carve_depth = max(float(w.h[s.carve_to]), cfg["channel_min_depth"])


def _depths(sources: list[_Source], cfg: dict, w: _World) -> np.ndarray:
    """Model depth after carving (never shallower) and channels (coastal cell's depth after
    carving, >= channel_min_depth), largest source first."""
    h = w.h.copy()
    for s in sources:
        for c in s.carve:
            h[c] = max(h[c], s.carve_depth)
    for s in sources:
        for c in s.channel:
            h[c] = max(h[s.cell], cfg["channel_min_depth"])
    return h


# --- the build ----------------------------------------------------------------------------


@dataclass
class _Result:
    cfg: dict
    w: _World
    found: list[_River]
    n_cut: int
    kept: list[_River]
    sources: list[_Source]
    wet: np.ndarray
    h: np.ndarray
    review: list[str]
    summary: dict


def _review_items(sources: list[_Source], rivers: list[_River]) -> list[str]:
    items = []
    for s in sources:
        for p in s.parts:
            if p.km > FAR_KM:
                items.append(f"end cell far from model water: {p.river.id} ({p.name}) {p.km:.1f} km "
                             f"from its coastal cell {s.cell}")  # fmt: skip
        if s.carve:
            items.append(f"carved: source {s.main.river.id} ({s.main.name}) at {s.cell} dries in the "
                         f"wet_reference run: {len(s.carve)} cell(s) deepened to {s.carve_depth:.2f} m, "
                         f"to always-wet {s.carve_to}")  # fmt: skip
        if len(s.channel) < s.want:
            items.append(f"short channel: source {s.main.river.id} ({s.main.name}) at {s.cell}: "
                         f"{len(s.channel)} of {s.want} cells")  # fmt: skip
    for r in rivers:
        items += [f"override {r.id}: {text}" for text in r.overrides]
    return items


def _compute(cfg: dict) -> _Result:
    w = _read_inputs(cfg)
    found = _find_rivers(w)
    n_cut = _share_cut([r.rank_flow for r in found], cfg["share"])
    kept = found[:n_cut]
    _apply_gauges(cfg, w, found, kept)
    kept = _apply_overrides(cfg, w, found, kept)
    if not kept:
        raise ValueError("no river kept")
    coast = _Coast.from_mask(w.mask, w.lon, w.lat)
    parts = _drop_faceless_delta_cells(_place(kept, coast, w), w.mask)
    own = _own_sites(cfg, w, found)
    for p in parts:
        p.temp, p.temp_from = _part_temperature(p, own, cfg, w)
    sources = _group(parts, w)
    wet = _cut_channels(sources, cfg, w, coast)
    _carve(sources, cfg, w)
    h = _depths(sources, cfg, w)
    everyone = list({r.id: r for r in found + kept}.values())
    review = list(w.held.values()) + _review_items(sources, everyone)
    return _Result(cfg, w, found, n_cut, kept, sources, wet, h, review,
                   _summary(w, found, kept, sources, review))  # fmt: skip


def _summary(w: _World, found, kept, sources, review) -> dict:
    def mean(x):
        return float(x[w.sel].mean())

    return {
        "rivers_found": len(found),
        "rivers_kept": len(kept),
        "sources": len(sources),
        "flow_glofas_found": sum(r.rank_flow for r in found),
        "flow_glofas_kept": sum(mean(r.glofas) for r in kept),
        "flow_sources": sum(mean(s.flow) for s in sources),
        "short_channels": sum(len(s.channel) < s.want for s in sources),
        "carved_sources": sum(bool(s.carve) for s in sources),
        "review": review,
    }


def build(config: str | Path, out: str | Path, preview: bool = False) -> dict:
    """Build the river sources described by the TOML `config` into the new folder `out`.

    With preview, only the review maps and tables are written. Returns the summary: rivers
    found and kept, sources, total flow [m3/s] (GloFAS and after gauges/overrides, mean over
    select_period), short channels and review items. Raises FileExistsError if `out` exists,
    FileNotFoundError for a missing input, ValueError for a bad config or data that does not
    fit; nothing is written then.
    """
    out = Path(out)
    if out.exists():
        raise FileExistsError(f"{out} exists; pick a new folder")
    cfg = _load_config(Path(config))
    res = _compute(cfg)
    out.parent.mkdir(parents=True, exist_ok=True)
    tmp = Path(tempfile.mkdtemp(dir=out.parent, prefix=f".{out.name}."))
    tmp.chmod(0o755)  # mkdtemp makes it private; the output is an ordinary folder
    try:
        _write_review(res, tmp, preview)
        if not preview:
            _write_croco(res, tmp)
        tmp.rename(out)
    except BaseException:
        shutil.rmtree(tmp, ignore_errors=True)
        raise
    return {**res.summary, "out": out}


# --- CROCO files --------------------------------------------------------------------------


def _write_runoff(res: _Result, path: Path) -> None:
    w, cfg = res.w, res.cfg
    days = w.days[w.run]
    origin = np.datetime64(datetime.date.fromisoformat(cfg["origin"]), "s")
    t = (days - origin) / np.timedelta64(1, "D")
    names = [s.main.name[:40] for s in res.sources]
    with netCDF4.Dataset(path, "w") as nc:
        nc.createDimension("qbar_time", None)
        nc.createDimension("temp_src_time", len(t))
        nc.createDimension("salt_src_time", len(t))
        nc.createDimension("n_qbar", len(res.sources))
        nc.createDimension("name_len", 40)
        for tname in ("qbar_time", "temp_src_time", "salt_src_time"):
            v = nc.createVariable(tname, "f8", (tname,))
            v.long_name, v.units = (
                "time (daily means at noon)",
                f"days since {cfg['origin']} 00:00:00",
            )
            v[:] = t
        specs = (("Qbar", "qbar_time", "runoff discharge", "m3 s-1", [s.flow for s in res.sources]),
                 ("temp_src", "temp_src_time", "runoff temperature", "degree Celsius",
                  [s.temp for s in res.sources]),
                 ("salt_src", "salt_src_time", "runoff salinity", "psu",
                  [np.full(len(w.days), cfg["temperature"]["salinity"]) for _ in res.sources]))  # fmt: skip
        for name, tdim, long_name, units, rows in specs:
            v = nc.createVariable(name, "f8", ("n_qbar", tdim))
            v.long_name, v.units = long_name, units
            v[:] = np.array([r[w.run] for r in rows])
        v = nc.createVariable("runoff_name", "S1", ("n_qbar", "name_len"))
        v.long_name = "source name (its largest river)"
        v[:] = netCDF4.stringtochar(np.array(names, dtype="S40"))
        nc.title = "CROCO river point sources (PSOURCE_NCFILE, PSOURCE_NCFILE_TS)"
        nc.grd_file = str(cfg["grid"])
        nc.alligator_version = metadata.version("croco-pod")


def _write_psource_txt(res: _Result, path: Path) -> None:
    """The psource_ncfile: block (NT = 2: temp, salt; Tsrc0 = mean over the run, read only
    without PSOURCE_NCFILE_TS, ignored with it)."""
    w, sal = res.w, res.cfg["temperature"]["salinity"]
    lines = ["psource_ncfile:   Nsrc  Isrc  Jsrc  Dsrc qbardir  Lsrc  Tsrc   runoff file name",
             "                  croco_runoff.nc", f"                  {len(res.sources)}"]  # fmt: skip
    for s in res.sources:
        isrc, jsrc, dsrc, qdir = s.face
        tmean = float(s.temp[w.run].mean())
        lines.append(f"                  {isrc:5d} {jsrc:5d}  {dsrc:1d}  {qdir:2d}   T T  "
                     f"{tmean:5.2f} {sal:5.2f}")  # fmt: skip
    path.write_text("\n".join(lines) + "\n")


def _masks(wet: np.ndarray) -> dict[str, np.ndarray]:
    m = wet.astype(float)
    mu = m[:, :-1] * m[:, 1:]
    mv = m[:-1, :] * m[1:, :]
    return {
        "mask_rho": m,
        "mask_u": mu,
        "mask_v": mv,
        "mask_psi": mu[:-1, :] * mu[1:, :],
    }


MASK_DIMS = {"mask_u": ("eta_rho", "xi_u"), "mask_v": ("eta_v", "xi_rho"),
             "mask_psi": ("eta_psi", "xi_psi")}  # fmt: skip


def _write_grid(res: _Result, path: Path) -> None:
    """Grid copy: channel cells wet in every mask; depths after carving and channels (_depths)."""
    shutil.copyfile(res.cfg["grid"], path)
    with netCDF4.Dataset(path, "a") as g:
        g.set_auto_mask(False)
        g["h"][:] = res.h
        masks = _masks(res.wet)
        for name, value in masks.items():
            if name not in g.variables:
                for dim, size in zip(MASK_DIMS[name], value.shape):
                    if dim not in g.dimensions:
                        g.createDimension(dim, size)
                g.createVariable(name, "f8", MASK_DIMS[name])
            g[name][:] = value
        g.rivers = "channel cells cut by alligator.rivers (croco-rivers)"


def _patch_rho(v, res: _Result) -> None:
    if v.shape[-2:] != res.wet.shape:
        raise ValueError(
            f"initial file {v.name} is {v.shape[-2:]}, grid is {res.wet.shape}"
        )
    a = v[:]
    for s in res.sources:
        for c in s.carve:
            a[..., c[0], c[1]] = a[..., s.carve_to[0], s.carve_to[1]]
    for s in res.sources:
        for c in s.channel:
            a[..., c[0], c[1]] = a[..., s.cell[0], s.cell[1]]
    v[:] = a


def _write_ini(res: _Result, path: Path) -> None:
    """Initial copy: carved cells take their always-wet cell's values (sea level, T, S, ...), then
    new water cells take their coastal cell's; new wet faces are at rest."""
    shutil.copyfile(res.cfg["initial"], path)
    new, old = _masks(res.wet), _masks(res.w.mask)
    faces = {
        "xi_u": new["mask_u"] > old["mask_u"],
        "eta_v": new["mask_v"] > old["mask_v"],
    }
    with netCDF4.Dataset(path, "a") as nc:
        nc.set_auto_mask(False)
        for v in nc.variables.values():
            dims = v.dimensions[-2:]
            if dims == ("eta_rho", "xi_rho"):
                _patch_rho(v, res)
            elif dims in (("eta_rho", "xi_u"), ("eta_v", "xi_rho")):
                a = v[:]
                a[..., faces["xi_u" if dims[1] == "xi_u" else "eta_v"]] = 0.0
                v[:] = a


def _write_croco(res: _Result, tmp: Path) -> None:
    _write_runoff(res, tmp / "croco_runoff.nc")
    _write_psource_txt(res, tmp / "croco_in_psource.txt")
    _write_grid(res, tmp / "croco_grd_rivers.nc")
    _write_ini(res, tmp / "croco_ini_rivers.nc")


# --- review outputs -------------------------------------------------------------------------


def _write_review(res: _Result, tmp: Path, preview: bool) -> None:
    _write_csv(res, tmp / "sources.csv")
    _write_geojson(res, tmp / "sources.geojson")
    for kind in ("sources", "temperature", "glacier"):
        _draw_maps(res, kind, tmp / f"map_{kind}.png")
    _draw_flows(res, tmp / "flow_distribution.png")
    _write_sources_md(res, tmp / "SOURCES.md", preview)


def _mean(res: _Result, series: np.ndarray) -> float:
    return float(series[res.w.sel].mean())


def _overridden(s: _Source) -> bool:
    return any(p.river.overrides for p in s.parts)


CSV_HEAD = ["rank", "source_id", "name", "flow_m3s", "glofas_m3s", "names", "river_ids", "n_rivers",
            "coast_j", "coast_i", "coast_lat", "coast_lon", "channel_cells", "head_j", "head_i",
            "head_lat", "head_lon", "Isrc", "Jsrc", "Dsrc", "qbardir", "temp_C", "temp_from",
            "glacier_pct", "max_km_end_to_coast", "overrides", "carve_cells", "carve_depth_m"]  # fmt: skip


def _csv_row(rank: int, s: _Source, res: _Result) -> list:
    w = res.w
    head = s.head
    overrides = sorted({t for p in s.parts for t in p.river.overrides})
    return [rank, s.main.river.id, s.main.name, f"{_mean(res, s.flow):.1f}", f"{_mean(res, s.glofas):.1f}",
            "+".join(p.name for p in s.parts), "+".join(p.river.id for p in s.parts), len(s.parts),
            s.cell[0], s.cell[1], f"{w.lat[s.cell]:.3f}", f"{w.lon[s.cell]:.3f}", len(s.channel),
            head[0], head[1], f"{w.lat[head]:.3f}", f"{w.lon[head]:.3f}", *s.face,
            f"{_mean(res, s.temp):.2f}", "; ".join(sorted({p.temp_from for p in s.parts})),
            f"{100 * s.glacier:.1f}", f"{max(p.km for p in s.parts):.1f}", " | ".join(overrides),
            len(s.carve), f"{s.carve_depth:.2f}" if s.carve else ""]  # fmt: skip


def _write_csv(res: _Result, path: Path) -> None:
    with open(path, "w", newline="") as f:
        out = csv.writer(f)
        out.writerow(CSV_HEAD)
        for rank, s in enumerate(res.sources, 1):
            out.writerow(_csv_row(rank, s, res))


def _cell_ring(w: _World, j: int, i: int) -> list:
    """Corners of rho cell (j, i), half-way to its neighbours."""
    ny, nx = w.lon.shape
    dx = (
        0.5
        * abs(w.lon[j, min(i + 1, nx - 1)] - w.lon[j, max(i - 1, 0)])
        / (1 + (0 < i < nx - 1))
    )
    dy = (
        0.5
        * abs(w.lat[min(j + 1, ny - 1), i] - w.lat[max(j - 1, 0), i])
        / (1 + (0 < j < ny - 1))
    )
    lo, la = w.lon[j, i], w.lat[j, i]
    ring = [
        (lo - dx, la - dy),
        (lo + dx, la - dy),
        (lo + dx, la + dy),
        (lo - dx, la + dy),
        (lo - dx, la - dy),
    ]
    return [[round(float(x), 5), round(float(y), 5)] for x, y in ring]


def _feature(kind: str, geometry: dict, **props) -> dict:
    return {
        "type": "Feature",
        "properties": {"kind": kind, **props},
        "geometry": geometry,
    }


def _source_features(rank: int, s: _Source, res: _Result) -> list[dict]:
    w = res.w
    pt = [round(float(w.lon[s.head]), 5), round(float(w.lat[s.head]), 5)]
    row = dict(zip(CSV_HEAD, _csv_row(rank, s, res)))
    feats = [_feature("source", {"type": "Point", "coordinates": pt}, **row)]
    for c in s.channel:
        feats.append(_feature("channel cell", {"type": "Polygon", "coordinates": [_cell_ring(w, *c)]},
                              rank=rank, source_id=row["source_id"]))  # fmt: skip
    for p in s.parts:
        line = [[round(lo, 5), round(la, 5)] for la, lo in p.trace][::-1]
        feats.append(_feature("GloFAS course (last ~10 km)", {"type": "LineString", "coordinates": line},
                              rank=rank, river_id=p.river.id, glofas_m3s=round(_mean(res, p.glofas), 1)))  # fmt: skip
        link = [[round(p.lon, 5), round(p.lat, 5)], pt]
        feats.append(_feature("end cell to source", {"type": "LineString", "coordinates": link},
                              rank=rank, river_id=p.river.id, km=round(p.km, 1)))  # fmt: skip
    return feats


def _write_geojson(res: _Result, path: Path) -> None:
    feats = []
    for rank, s in enumerate(res.sources, 1):
        feats += _source_features(rank, s, res)
    kept = {r.id for r in res.kept}
    for r in res.found:
        feats.append(_feature("GloFAS river end", {"type": "Point", "coordinates": [r.lon, r.lat]},
                              river_id=r.id, glofas_m3s=round(r.rank_flow, 1), kept=r.id in kept))  # fmt: skip
    path.write_text(json.dumps({"type": "FeatureCollection", "features": feats}))


def _views(res: _Result) -> list[tuple[str, tuple[float, float, float, float]]]:
    w = res.w
    views = [("whole grid", (w.lon.min(), w.lon.max(), w.lat.min(), w.lat.max()))]
    for z in res.cfg["review"]["zoom"]:
        views.append((z["name"], (*sorted(z["lon"]), *sorted(z["lat"]))))
    return views


MARKERS = {"own": "o", "glacial": "s", "non-glacial": "^", "override": "D"}


def _style(kind: str, s: _Source, res: _Result) -> dict:
    """Marker style of one source on map `kind`."""
    edge = "tab:red" if _overridden(s) else "k"
    if kind == "sources":
        return {
            "facecolor": "none",
            "edgecolor": "tab:red" if _overridden(s) else "tab:blue",
            "marker": "o",
        }
    if kind == "glacier":
        return {"c": [100 * s.glacier], "cmap": "Blues", "vmin": 0, "vmax": 50, "edgecolor": edge,
                "marker": "o"}  # fmt: skip
    origin = s.main.temp_from.split(" ")[0].split("(")[0]
    return {"c": [_mean(res, s.temp)], "cmap": "coolwarm", "vmin": 4, "vmax": 14, "edgecolor": edge,
            "marker": MARKERS.get(origin, "D")}  # fmt: skip


def _draw_background(ax, res: _Result) -> None:
    w = res.w
    ax.pcolormesh(w.lon, w.lat, np.where(w.mask, 1.0, 0.0), cmap="Greys_r", vmin=-0.4, vmax=1.6,
                  shading="auto")  # fmt: skip
    carved = np.zeros_like(w.mask)
    for s in res.sources:
        for c in s.carve:
            carved[c] = True
    ax.pcolormesh(w.lon, w.lat, np.where(carved, 1.0, np.nan), cmap="cool", vmin=0, vmax=1,
                  shading="auto")  # fmt: skip
    new = res.wet & ~w.mask
    ax.pcolormesh(
        w.lon,
        w.lat,
        np.where(new, 1.0, np.nan),
        cmap="autumn",
        vmin=0,
        vmax=1,
        shading="auto",
    )


def _draw_view(ax, res: _Result, kind: str, title: str, box, zoom: bool):
    w = res.w
    _draw_background(ax, res)
    fmax = max(_mean(res, s.flow) for s in res.sources)
    sc = None
    for s in res.sources:
        for p in s.parts:
            tr = np.array(p.trace)
            ax.plot(tr[:, 1], tr[:, 0], color="tab:blue", lw=0.8)
            ax.plot(
                [p.lon, w.lon[s.head]],
                [p.lat, w.lat[s.head]],
                color="tab:blue",
                lw=0.5,
                ls=":",
            )
        size = 10 + 600 * _mean(res, s.flow) / fmax
        sc = ax.scatter(
            w.lon[s.head],
            w.lat[s.head],
            s=size,
            linewidth=1.0,
            zorder=4,
            **_style(kind, s, res),
        )
        if zoom:
            _label_source(ax, res, s, box)
    x0, x1, y0, y1 = box
    ax.set_xlim(x0, x1)
    ax.set_ylim(y0, y1)
    ax.set_aspect(1 / math.cos(math.radians(0.5 * (y0 + y1))))
    ax.set_title(title, fontsize=10)
    return sc


def _label_source(ax, res: _Result, s: _Source, box) -> None:
    w = res.w
    x, y = w.lon[s.head], w.lat[s.head]
    flow = _mean(res, s.flow)
    if flow < res.cfg["review"]["label_min_flow"] or not (
        box[0] < x < box[1] and box[2] < y < box[3]
    ):
        return
    text = f"{flow:.0f} m³/s, {_mean(res, s.temp):.1f}°C\n{s.main.river.id}"
    ax.annotate(text, (x, y), fontsize=6, xytext=(4, 3), textcoords="offset points")


TITLES = {
    "sources": "River sources, mean over select_period: circle area ~ flow, at the channel head; "
    "yellow = channel cells; magenta = carved drying cells; blue lines = GloFAS course (last ~10 km), dotted = end cell to source; "
    "red outline = overridden",
    "temperature": "Sources coloured by mean river temperature; marker = origin (o own gauge, "
    "square glacial, triangle non-glacial, diamond override); red edge = overridden",
    "glacier": "Sources coloured by basin glacier fraction (%); red edge = overridden",
}


def _draw_maps(res: _Result, kind: str, path: Path) -> None:
    views = _views(res)
    ncol = 2 if len(views) > 1 else 1
    nrow = math.ceil(len(views) / ncol)
    fig = Figure(figsize=(8 * ncol, 7 * nrow))
    axs = fig.subplots(nrow, ncol, squeeze=False)
    sc = None
    for k, (title, box) in enumerate(views):
        sc = _draw_view(axs.flat[k], res, kind, title, box, zoom=k > 0)
    for ax in list(axs.flat)[len(views) :]:
        ax.axis("off")
    if kind != "sources":
        label = (
            "river temperature (°C)"
            if kind == "temperature"
            else "basin glacier fraction (%)"
        )
        fig.colorbar(sc, ax=axs, shrink=0.5, label=label)
    fig.suptitle(TITLES[kind], fontsize=9)
    fig.savefig(path, dpi=90)


def _draw_flows(res: _Result, path: Path) -> None:
    fig = Figure(figsize=(14, 5))
    a, b = fig.subplots(1, 2)
    flows = [r.rank_flow for r in res.found]
    rank = np.arange(1, len(flows) + 1)
    a.semilogy(rank, flows, ".", color="grey", ms=3, label="GloFAS river ends")
    a.semilogy(
        rank[: res.n_cut],
        flows[: res.n_cut],
        ".",
        color="tab:blue",
        ms=4,
        label="kept by share",
    )
    a.axvline(
        res.n_cut + 0.5,
        color="tab:red",
        lw=1,
        label=f"share {res.cfg['share']:.0%} cut",
    )
    a.set_xlabel("rank")
    a.set_ylabel("GloFAS mean flow over select_period (m³/s)")
    a.legend()
    gauged = [r for r in res.kept if r.gauges]
    x = np.arange(len(gauged))
    b.bar(x - 0.2, [_mean(res, r.glofas) for r in gauged], 0.4, label="GloFAS")
    b.bar(x + 0.2, [_mean(res, r.flow) for r in gauged], 0.4, label="gauge")
    b.set_xticks(x, [r.name for r in gauged], rotation=30, fontsize=8)
    b.set_ylabel("mean flow over select_period (m³/s)")
    b.set_title("gauged rivers")
    b.legend()
    fig.tight_layout()
    fig.savefig(path, dpi=90)


def _sha256(path: Path) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for block in iter(lambda: f.read(1 << 20), b""):
            h.update(block)
    return h.hexdigest()


def _input_files(cfg: dict) -> list[Path]:
    files = [cfg[k] for k in PATH_KEYS] + [g["usgs"] for g in cfg["gauge"]]
    files.append(cfg["temperature"]["series"])
    for o in cfg["override"]:
        files += [
            o[k]["file"] for k in ("flow", "temperature") if k in o and "file" in o[k]
        ]
    return list(dict.fromkeys(files))


def _write_sources_md(res: _Result, path: Path, preview: bool) -> None:
    cfg, s = res.cfg, res.summary
    now = datetime.datetime.now(datetime.UTC)
    mode = " (preview: no CROCO files)" if preview else ""
    lines = [
        "# River sources",
        "",
        (
            f"Built by `alligator.rivers` ({metadata.version('croco-pod')}) on {now:%Y-%m-%d}{mode}. "
            "Design: `alligator/design/rivers.md`."
        ),
        "",
        "## Summary",
        "",
        (
            f"- GloFAS river ends in the grid's box with mean >= {MIN_FLOW:g} m3/s: "
            f"{s['rivers_found']}, {s['flow_glofas_found']:.0f} m3/s"
        ),
        (
            f"- kept: {s['rivers_kept']} rivers ({res.n_cut} by the {cfg['share']:.0%} share, "
            f"then overrides), GloFAS {s['flow_glofas_kept']:.0f} m3/s"
        ),
        f"- sources: {s['sources']}, {s['flow_sources']:.0f} m3/s after gauges and overrides",
        f"- short channels: {s['short_channels']}",
        "",
        "## Overrides applied",
        "",
    ]
    applied = [r for r in res.review if r.startswith("override ")]
    lines += [f"- {item.removeprefix('override ')}" for item in applied] or ["- none"]
    lines += ["", "## Review items", ""]
    lines += [f"- {item}" for item in res.review] or ["- none"]
    lines += ["", "## Inputs", "", "| file | bytes | SHA-256 |", "|---|---|---|"]
    lines += [
        f"| `{p}` | {p.stat().st_size} | `{_sha256(p)}` |" for p in _input_files(cfg)
    ]
    lines += [
        "",
        f"## Config (`{cfg['_path']}`)",
        "",
        "```toml",
        cfg["_text"].rstrip(),
        "```",
        "",
    ]
    path.write_text("\n".join(lines))
