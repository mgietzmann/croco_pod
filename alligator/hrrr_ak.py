"""Build a CROCO bulk-forcing file on a model grid from NOAA's HRRR-Alaska (3 km).

Design: alligator/design/hrrr_ak.md.
"""

import datetime
import http.client
import os
import time
from importlib import metadata
from pathlib import Path

import eccodes
import netCDF4
import numpy as np
from pyproj import Proj
from scipy.interpolate import RegularGridInterpolator
from scipy.ndimage import distance_transform_edt

WORKSPACE = Path(__file__).resolve().parent.parent
DEFAULT_CACHE = WORKSPACE / ".cache" / "hrrr_ak"
HOST = "noaa-hrrr-bdp-pds.s3.amazonaws.com"
USER_AGENT = "croco-pod-research/0.1"
RUN_EVERY_H = 3
RETRIES = 4

# key: (GRIB variable, level, time label in f0k; {k} = lead hour)
FIELDS = {
    "tmp": ("TMP", "2 m above ground", "{k} hour fcst"),
    "rh": ("RH", "2 m above ground", "{k} hour fcst"),
    "dswrf": ("DSWRF", "surface", "{k} hour fcst"),
    "uswrf": ("USWRF", "surface", "{k} hour fcst"),
    "dlwrf": ("DLWRF", "surface", "{k} hour fcst"),
    "ulwrf": ("ULWRF", "surface", "{k} hour fcst"),
    "apcp": ("APCP", "surface", "{km1}-{k} hour acc fcst"),
    "ugrd": ("UGRD", "10 m above ground", "{k} hour fcst"),
    "vgrd": ("VGRD", "10 m above ground", "{k} hour fcst"),
    "mslma": ("MSLMA", "mean sea level", "{k} hour fcst"),
    "land": ("LAND", "surface", "{k} hour fcst"),
}
GEOMETRY_KEYS = (
    "Nx", "Ny", "DxInMetres", "DyInMetres", "LaDInDegrees", "orientationOfTheGridInDegrees",
    "latitudeOfFirstGridPointInDegrees", "longitudeOfFirstGridPointInDegrees", "radius",
)  # fmt: skip
OUT_VARS = {  # name: (long name, units)
    "tair": ("surface air temperature 2 m", "Celsius"),
    "rhum": ("surface air relative humidity 2 m", "fraction"),
    "radsw": ("net shortwave radiation, positive downward", "Watts meter-2"),
    "radlw": (
        "net longwave radiation, positive upward (CROCO without BULK_LW)",
        "Watts meter-2",
    ),
    "radlw_in": ("downward longwave radiation (CROCO with BULK_LW)", "Watts meter-2"),
    "prate": ("precipitation rate", "centimeter day-1"),
    "uwnd": ("10 m wind along xi", "meter second-1"),
    "vwnd": ("10 m wind along eta", "meter second-1"),
    "patm": ("sea level pressure", "Pascal"),
}


class HrrrError(RuntimeError):
    """A run, index line or field is missing or wrong; nothing is written."""


# --- times -------------------------------------------------------------------


def _parse_hour(text: str) -> datetime.datetime:
    t = datetime.datetime.fromisoformat(text)
    if (t.minute, t.second, t.microsecond) != (0, 0, 0):
        raise ValueError(f"not a whole hour: {text}")
    return t.replace(tzinfo=None)


def _hours(start: str, end: str) -> list[datetime.datetime]:
    t0, t1 = _parse_hour(start), _parse_hour(end)
    if t0 > t1:
        raise ValueError(f"start {start} is after end {end}")
    n = int((t1 - t0) / datetime.timedelta(hours=1))
    return [t0 + datetime.timedelta(hours=i) for i in range(n + 1)]


def _source(t: datetime.datetime) -> tuple[datetime.datetime, int]:
    """Run and lead (1-3 h) for valid hour t: the newest 3-hourly run before t."""
    k = (t.hour - 1) % RUN_EVERY_H + 1
    return t - datetime.timedelta(hours=k), k


def _remote(run: datetime.datetime, k: int) -> str:
    return f"hrrr.{run:%Y%m%d}/alaska/hrrr.t{run:%H}z.wrfsfcf{k:02d}.ak.grib2"


# --- index and download ------------------------------------------------------


def _parse_idx(text: str, k: int) -> dict[str, tuple[int, int | None]]:
    """{field key: (first byte, last byte or None for the end of the file)} for lead k."""
    rows = [line.split(":") for line in text.splitlines() if line.strip()]
    starts = [int(r[1]) for r in rows]
    found: dict[str, tuple[int, int | None]] = {}
    for key, (var, level, label) in FIELDS.items():
        want = label.format(k=k, km1=k - 1)
        hits = [
            i
            for i, r in enumerate(rows)
            if r[3] == var and r[4] == level and r[5] == want
        ]
        if not hits:
            raise HrrrError(f"{var} ({level}, {want}) not in the index")
        if len(hits) > 1:
            raise HrrrError(
                f"{var} ({level}, {want}) listed {len(hits)} times in the index"
            )
        i = hits[0]
        found[key] = (starts[i], starts[i + 1] - 1 if i + 1 < len(rows) else None)
    return found


class _Fetcher:
    """One keep-alive HTTPS connection to the public bucket, requests one after another."""

    def __init__(self, host: str = HOST):
        self.host = host
        self.conn = None

    def get(
        self, path: str, first: int | None = None, last: int | None = None
    ) -> bytes:
        headers = {"User-Agent": USER_AGENT}
        if first is not None:
            headers["Range"] = f"bytes={first}-{'' if last is None else last}"
        for attempt in range(RETRIES):
            try:
                if self.conn is None:
                    self.conn = http.client.HTTPSConnection(self.host, timeout=120)
                self.conn.request("GET", "/" + path, headers=headers)
                resp = self.conn.getresponse()
                body = resp.read()
                if resp.status not in (200, 206):
                    raise HrrrError(f"HTTP {resp.status} for {path}")
                return body
            except (OSError, http.client.HTTPException):
                self.close()
                if attempt == RETRIES - 1:
                    raise
                time.sleep(2**attempt)
        raise AssertionError("unreachable")

    def close(self) -> None:
        if self.conn is not None:
            self.conn.close()
        self.conn = None


def _write_atomic(path: Path, data: bytes) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    part = path.with_name(path.name + ".part")
    part.write_bytes(data)
    part.rename(path)


def _fetch_hour(fetcher, cache: Path, t: datetime.datetime) -> dict[str, Path]:
    """Cached GRIB2 message per field for valid hour t (downloads what is missing)."""
    run, k = _source(t)
    remote = _remote(run, k)
    idx_path = cache / (remote + ".idx")
    if not idx_path.exists():
        _write_atomic(idx_path, fetcher.get(remote + ".idx"))
    ranges = _parse_idx(idx_path.read_text(), k)
    out = {}
    stem = cache / remote.removesuffix(".grib2")
    for key, (first, last) in ranges.items():
        var, level, _ = FIELDS[key]
        path = stem / f"{var}_{level.replace(' ', '_')}.grib2"
        if not (
            path.exists() and (last is None or path.stat().st_size == last - first + 1)
        ):
            data = fetcher.get(remote, first, last)
            if last is not None and len(data) != last - first + 1:
                raise HrrrError(
                    f"{remote} {var}: got {len(data)} bytes, index says {last - first + 1}"
                )
            if data[:4] != b"GRIB" or data[-4:] != b"7777":
                raise HrrrError(f"{remote} {var}: not one complete GRIB message")
            _write_atomic(path, data)
        out[key] = path
    return out


# --- GRIB reading and geometry -------------------------------------------------


def _read(path: Path) -> tuple[np.ndarray, dict]:
    """Values (Ny, Nx), first row south, and the grid geometry of one GRIB2 message."""
    h = eccodes.codes_new_from_message(path.read_bytes())
    try:
        geo = {key: eccodes.codes_get(h, key) for key in GEOMETRY_KEYS}
        if eccodes.codes_get(h, "gridType") != "polar_stereographic":
            raise HrrrError(f"{path}: not a polar stereographic grid")
        if eccodes.codes_get(h, "scanningMode") != 64:
            raise HrrrError(f"{path}: unexpected scanning mode")
        values = eccodes.codes_get_values(h).astype(float)
        if eccodes.codes_get(h, "bitmapPresent"):
            values[values == eccodes.codes_get(h, "missingValue")] = np.nan
    finally:
        eccodes.codes_release(h)
    return values.reshape(geo["Ny"], geo["Nx"]), geo


class _Hrrr:
    """HRRR polar stereographic x/y axes, cropped to a box around the model grid."""

    def __init__(self, geo: dict, lon: np.ndarray, lat: np.ndarray, margin: float):
        self.geo = geo
        self.lov = geo["orientationOfTheGridInDegrees"]
        self.proj = Proj(proj="stere", lat_0=90, lat_ts=geo["LaDInDegrees"], lon_0=self.lov,
                         R=geo["radius"])  # fmt: skip
        lon1 = (geo["longitudeOfFirstGridPointInDegrees"] + 180) % 360 - 180
        x0, y0 = self.proj(lon1, geo["latitudeOfFirstGridPointInDegrees"])
        x = x0 + np.arange(geo["Nx"]) * geo["DxInMetres"]
        y = y0 + np.arange(geo["Ny"]) * geo["DyInMetres"]
        # crop: HRRR cells around the grid + margin (box corners and edges projected)
        lo = np.linspace(lon.min() - margin, lon.max() + margin, 50)
        la = np.linspace(lat.min() - margin, lat.max() + margin, 50)
        edge_lon = np.concatenate([lo, lo, np.full(50, lo[0]), np.full(50, lo[-1])])
        edge_lat = np.concatenate([np.full(50, la[0]), np.full(50, la[-1]), la, la])
        bx, by = self.proj(edge_lon, edge_lat)
        i0, i1 = np.searchsorted(x, bx.min()) - 2, np.searchsorted(x, bx.max()) + 2
        j0, j1 = np.searchsorted(y, by.min()) - 2, np.searchsorted(y, by.max()) + 2
        if i0 < 0 or j0 < 0 or i1 > len(x) or j1 > len(y):
            raise HrrrError("grid + margin is not inside the HRRR-Alaska domain")
        self.crop = np.s_[j0:j1, i0:i1]
        self.x, self.y = x[i0:i1], y[j0:j1]
        self.lon2d, _ = self.proj(*np.meshgrid(self.x, self.y), inverse=True)
        self.mx, self.my = self.proj(lon, lat)  # model rho points in HRRR x/y

    def check(self, geo: dict) -> None:
        if geo != self.geo:
            raise HrrrError("HRRR grid geometry changed between messages")

    def to_model(self, field: np.ndarray) -> np.ndarray:
        f = RegularGridInterpolator((self.y, self.x), field)
        return f(np.column_stack([self.my.ravel(), self.mx.ravel()])).reshape(
            self.mx.shape
        )


def _fill_land(field: np.ndarray, land: np.ndarray) -> np.ndarray:
    """Land points take the value of the nearest sea point."""
    if not (land < 0.5).any():
        raise HrrrError("no sea point in the cropped HRRR area")
    _, (jj, ii) = distance_transform_edt(land >= 0.5, return_indices=True)
    return field[jj, ii]


def _rotate_to_earth(u, v, lon, lov):
    """HRRR grid-relative (u, v) -> east/north; polar stereographic angle lon - LoV."""
    a = np.deg2rad(lon - lov)
    return u * np.cos(a) + v * np.sin(a), -u * np.sin(a) + v * np.cos(a)


def _rotate_to_grid(ue, vn, angle):
    """East/north -> model xi/eta, angle [radians] as in the CROCO grid file."""
    return ue * np.cos(angle) + vn * np.sin(angle), -ue * np.sin(angle) + vn * np.cos(
        angle
    )


def _convert(f: dict[str, np.ndarray]) -> dict[str, np.ndarray]:
    """HRRR fields (on model points, winds already along xi/eta) -> CROCO bulk variables."""
    return {
        "tair": f["tmp"] - 273.15,
        "rhum": f["rh"] / 100.0,
        "radsw": f["dswrf"] - f["uswrf"],
        "radlw": f["ulwrf"] - f["dlwrf"],
        "radlw_in": f["dlwrf"],
        "prate": f["apcp"] * 2.4,  # kg m-2 (= mm) in 1 h -> cm/day
        "uwnd": f["ugrd"],
        "vwnd": f["vgrd"],
        "patm": f["mslma"],
    }


# --- build ---------------------------------------------------------------------


def _hour_fields(paths: dict[str, Path], hrrr, angle) -> dict[str, np.ndarray]:
    raw = {}
    for key, path in paths.items():
        values, geo = _read(path)
        hrrr.check(geo)
        raw[key] = values[hrrr.crop]
    ue, vn = _rotate_to_earth(raw["ugrd"], raw["vgrd"], hrrr.lon2d, hrrr.lov)
    raw["ugrd"], raw["vgrd"] = ue, vn
    land = raw.pop("land")
    on_model = {key: hrrr.to_model(_fill_land(val, land)) for key, val in raw.items()}
    on_model["ugrd"], on_model["vgrd"] = _rotate_to_grid(
        on_model["ugrd"], on_model["vgrd"], angle
    )
    return _convert(on_model)


def _create(
    path: Path, shape, origin: str, grid: Path, hours, sources
) -> netCDF4.Dataset:
    nc = netCDF4.Dataset(path, "w")
    nc.createDimension("eta_rho", shape[0])
    nc.createDimension("xi_rho", shape[1])
    nc.createDimension("bulk_time", None)
    t = nc.createVariable("bulk_time", "f8", ("bulk_time",))
    t.long_name = "time"
    t.units = f"days since {origin} 00:00:00"
    for name, (long_name, units) in OUT_VARS.items():
        v = nc.createVariable(name, "f4", ("bulk_time", "eta_rho", "xi_rho"))
        v.long_name, v.units = long_name, units
    nc.title = "CROCO bulk forcing from NOAA HRRR-Alaska (3 km)"
    nc.source = (
        f"https://{HOST}/ ; runs {_remote(*sources[0])} ... {_remote(*sources[-1])}"
    )
    nc.grd_file = str(grid)
    nc.period = f"{hours[0]:%Y-%m-%dT%H} to {hours[-1]:%Y-%m-%dT%H} UTC, hourly"
    nc.alligator_version = metadata.version("croco-pod")
    nc.created = datetime.datetime.now(datetime.UTC).strftime("%Y-%m-%dT%H:%M:%SZ")
    return nc


def _sources_md(out: Path, grid: Path, hours, sources, cache: Path) -> str:
    lines = [
        f"# Sources of {out.name}",
        "",
        (
            f"Built by `alligator.hrrr_ak` ({metadata.version('croco-pod')}) on "
            f"{datetime.datetime.now(datetime.UTC):%Y-%m-%d}. Design: `alligator/design/hrrr_ak.md`."
        ),
        "",
        f"- Grid: `{grid}`",
        f"- Period: {hours[0]:%Y-%m-%dT%H} to {hours[-1]:%Y-%m-%dT%H} UTC, {len(hours)} hourly records",
        f"- Archive: https://{HOST}/ (cache `{cache}`)",
        "- Fields: " + ", ".join(f"{v} ({lvl})" for v, lvl, _ in FIELDS.values()),
        (
            "- Conversions: tair = TMP - 273.15; rhum = RH/100; radsw = DSWRF - USWRF; "
            "radlw = ULWRF - DLWRF; radlw_in = DLWRF; prate = APCP(1 h) x 2.4 cm/day; "
            "winds rotated to the grid; patm = MSLMA"
        ),
        "",
        "| valid hour (UTC) | file |",
        "|---|---|",
    ]
    lines += [f"| {t:%Y-%m-%d %H} | `{_remote(*s)}` |" for t, s in zip(hours, sources)]
    return "\n".join(lines) + "\n"


def _read_grid(grid: Path):
    """Model rho-point lon (-180..180), lat and angle [radians] from a CROCO grid file."""
    with netCDF4.Dataset(grid) as g:
        g.set_auto_mask(False)
        lon = np.asarray(g["lon_rho"][:], float)
        lat = np.asarray(g["lat_rho"][:], float)
        has_angle = "angle" in g.variables
        angle = np.asarray(g["angle"][:], float) if has_angle else np.zeros_like(lon)
    return (lon + 180) % 360 - 180, lat, angle


def _write_record(nc, n: int, t, origin_dt, fields: dict) -> None:
    nc["bulk_time"][n] = (t - origin_dt) / datetime.timedelta(days=1)
    for name, val in fields.items():
        if not np.isfinite(val).all():
            raise HrrrError(f"{t:%Y-%m-%d %H}h: {name} has NaN on the model grid")
        nc[name][n] = val


def build(
    out,
    *,
    grid,
    start,
    end,
    margin=1.0,
    cache=None,
    origin="1900-01-01",
    fetcher=None,
    progress=None,
) -> Path:
    """Write the bulk file `out` for hours start..end (UTC) on `grid`. See the design doc."""
    out, grid = Path(out), Path(grid)
    cache = Path(cache) if cache else DEFAULT_CACHE
    if out.exists():
        raise FileExistsError(out)
    hours = _hours(start, end)
    origin_dt = datetime.datetime.fromisoformat(origin)
    lon, lat, angle = _read_grid(grid)
    sources = [_source(t) for t in hours]
    fetcher = fetcher or _Fetcher()
    tmp = out.with_name(f".{out.name}.{os.getpid()}.part")
    hrrr, nc = None, None
    try:
        for n, t in enumerate(hours):
            paths = _fetch_hour(fetcher, cache, t)
            if hrrr is None:
                hrrr = _Hrrr(_read(paths["land"])[1], lon, lat, margin)
                nc = _create(tmp, lon.shape, origin, grid, hours, sources)
            _write_record(nc, n, t, origin_dt, _hour_fields(paths, hrrr, angle))
            if progress and (t.hour == 23 or n == len(hours) - 1):
                progress(f"{t:%Y-%m-%d} done ({n + 1}/{len(hours)} hours)")
        nc.close()
        nc = None
        tmp.rename(out)
    finally:
        fetcher.close()
        if nc is not None:
            nc.close()
        tmp.unlink(missing_ok=True)
    text = _sources_md(out, grid, hours, sources, cache)
    out.with_name(out.name + ".sources.md").write_text(text)
    return out
