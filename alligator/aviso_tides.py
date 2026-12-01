"""Download FES tide harmonics from AVISO+ and crop them for croco_pytools' make_tides.py.

Design: alligator/design/aviso_tides.md.
"""

import datetime
import hashlib
import json
import lzma
import os
import shutil
import subprocess
import tarfile
import tempfile
from importlib import metadata
from pathlib import Path

import netCDF4
import numpy as np
import xarray as xr

# Shared with copernicus_login so both secrets files follow one set of rules.
from alligator.copernicus_login import _is_git_ignored, _read_secrets

WORKSPACE = Path(__file__).resolve().parent.parent
DEFAULT_SECRETS = WORKSPACE / ".secrets" / "aviso.env"
DEFAULT_CACHE = WORKSPACE / ".cache" / "aviso"
USER_KEY = "AVISO_USERNAME"
PASSWORD_KEY = "AVISO_PASSWORD"
FORMAT_HINT = f"{USER_KEY}=...\n{PASSWORD_KEY}=..."

HOST = "tds-odatis.aviso.altimetry.fr"
# THREDDS fileServer: the same files as the FTP/SFTP /auxiliary/tide_model/, 10x faster (design doc).
BASE_URL = f"https://{HOST}/thredds/fileServer/dataset-auxiliary-fes-tide-model"

# The 34 FES waves, as named in the FES2022b height files (<wave>_fes2022.nc.xz).
WAVES = (
    "2n2", "eps2", "j1", "k1", "k2", "l2", "lambda2", "m2", "m3", "m4", "m6", "m8",
    "mf", "mks2", "mm", "mn4", "ms4", "msf", "msqm", "mtm", "mu2", "n2", "n4", "nu2",
    "o1", "p1", "q1", "r2", "s1", "s2", "s4", "sa", "ssa", "t2",
)  # fmt: skip
# Other names for a wave (the FES2014 readme lists Lambda2 as "La2").
ALIASES = {"la2": "lambda2"}
DEFAULT_WAVES = ("M2", "S2", "N2", "K2", "K1", "O1", "P1", "Q1")

HEIGHTS_DIR = "fes2022b/ocean_tide_extrapolated"
TARBALLS = {
    "u": "fes2014a_currents/eastward_velocity.tar.xz",
    "v": "fes2014a_currents/northward_velocity.tar.xz",
}
OUT_DIRS = {"h": "fes2022b_h", "u": "fes2014a_u", "v": "fes2014a_v"}

Box = tuple[float, float, float, float]  # west, east, south, north [degrees]


# --- arguments ---------------------------------------------------------------


def _normalize_waves(waves) -> list[str]:
    names = []
    for wave in waves:
        name = ALIASES.get(wave.strip().lower(), wave.strip().lower())
        if name not in WAVES:
            raise ValueError(f"unknown wave {wave!r}; FES has: {' '.join(WAVES)}")
        if name not in names:
            names.append(name)
    if not names:
        raise ValueError("no waves given")
    return names


def _resolve_box(grid, box, margin: float) -> Box:
    if (grid is None) == (box is None):
        raise ValueError("give exactly one of grid or box")
    if grid is not None:
        with netCDF4.Dataset(grid) as ds:
            lon = np.asarray(ds["lon_rho"][:])
            lat = np.asarray(ds["lat_rho"][:])
        box = (lon.min(), lon.max(), lat.min(), lat.max())
    west, east, south, north = (float(x) for x in box)
    if south > north:
        raise ValueError(f"box south {south} is north of north {north}")
    return west - margin, east + margin, south - margin, north + margin


def _source_lon(west: float, east: float, lon_max: float) -> tuple[float, float]:
    """The box's west/east in the source's convention (0-360 if lon_max > 180, else -180-180)."""
    if east - west >= 360:
        raise ValueError("box spans all longitudes; that is not a regional model")
    if lon_max > 180:
        west, east = west % 360, east % 360
        seam = "0/360"
    else:
        west, east = (west + 180) % 360 - 180, (east + 180) % 360 - 180
        seam = "180"
    if west > east:
        raise ValueError(
            f"box crosses the source's {seam} longitude seam; that is not supported"
        )
    return west, east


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


# --- transfer ----------------------------------------------------------------


def _netrc_token(value: str) -> str:
    if value and not any(c.isspace() or c in '"\\' for c in value):
        return value
    return '"' + value.replace("\\", "\\\\").replace('"', '\\"') + '"'


def _curl(
    remote: str, creds: tuple[str, str], dest: Path | None = None, head: bool = False
) -> bytes:
    """GET (or HEAD) BASE_URL/remote over HTTPS; to dest (resuming a partial dest) or returned.

    The login goes in a netrc file in a private temporary folder, deleted on return.
    """
    url = f"{BASE_URL}/{remote}"
    with tempfile.TemporaryDirectory(prefix="aviso-") as tmp:
        netrc = Path(tmp) / "netrc"
        fd = os.open(netrc, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
        with os.fdopen(fd, "w") as f:
            user, password = (_netrc_token(v) for v in creds)
            f.write(f"machine {HOST} login {user} password {password}\n")
        cmd = ["curl", "-sS", "--fail", "--netrc-file", str(netrc), url]
        if head:
            cmd.append("--head")
        if dest is not None:
            cmd += ["-C", "-", "-o", str(dest)]
        result = subprocess.run(cmd, capture_output=True, check=False)
    if result.returncode != 0:
        err = result.stderr.decode(errors="replace").replace(tmp, "<tmp>")
        for secret in creds:
            err = err.replace(secret, "<hidden>")
        hint = {
            22: " (HTTP error; 401 = login refused or no FES subscription)",
            60: " (server certificate not trusted)",
        }.get(result.returncode, "")
        raise RuntimeError(
            f"curl failed on {remote}, exit {result.returncode}{hint}: {err.strip()}"
        )
    return result.stdout


def _size(remote: str, creds) -> int:
    """Exact size from a HEAD request's Content-Length (the catalog's dataSize is rounded)."""
    headers = _curl(remote, creds, head=True).decode(errors="replace")
    sizes = [
        int(line.split(":", 1)[1])
        for line in headers.splitlines()
        if line.lower().startswith("content-length:")
    ]
    if not sizes:
        raise RuntimeError(f"{remote}: the server sent no Content-Length")
    return sizes[-1]


def _sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            digest.update(chunk)
    return digest.hexdigest()


# --- cache -------------------------------------------------------------------


def _load_manifest(cache: Path) -> dict:
    path = cache / "manifest.json"
    return json.loads(path.read_text()) if path.is_file() else {}


def _save_manifest(cache: Path, manifest: dict) -> None:
    tmp = cache / "manifest.json.tmp"
    tmp.write_text(json.dumps(manifest, indent=1, sort_keys=True) + "\n")
    tmp.replace(cache / "manifest.json")


def _cached(cache: Path, manifest: dict, rel: str) -> bool:
    entry, path = manifest.get(rel), cache / rel
    return bool(
        entry
        and path.is_file()
        and path.stat().st_size == entry["size"]
        and _sha256(path) == entry["sha256"]
    )


def _download(cache: Path, manifest: dict, rel: str, creds, sha256=None) -> None:
    """Download rel to <cache>/<rel>.part (resuming one left by an interrupted run), check its
    size and (if given) SHA-256, then rename and record it."""
    final = cache / rel
    final.parent.mkdir(parents=True, exist_ok=True)
    part = final.with_name(final.name + ".part")
    size = _size(rel, creds)
    if part.exists() and part.stat().st_size > size:
        part.unlink()
    if not part.exists() or part.stat().st_size < size:
        _curl(rel, creds, part)
    got_size, got_sha = part.stat().st_size, _sha256(part)
    if got_size != size or (sha256 and got_sha != sha256):
        part.unlink()
        raise RuntimeError(
            f"{rel}: got {got_size} bytes, sha256 {got_sha}; "
            f"expected {size} bytes, sha256 {sha256 or '(not published)'}"
        )
    part.rename(final)
    manifest[rel] = {
        "size": got_size,
        "sha256": got_sha,
        "downloaded": datetime.date.today().isoformat(),
    }
    _save_manifest(cache, manifest)


def _ensure_downloads(cache: Path, waves: list[str], creds) -> dict:
    """Every remote file the waves need, valid in the cache. Returns rel -> manifest entry."""
    cache.mkdir(parents=True, exist_ok=True)
    manifest = _load_manifest(cache)
    heights = [f"{HEIGHTS_DIR}/{w}_fes2022.nc.xz" for w in waves]
    for rel in heights:
        if not _cached(cache, manifest, rel):
            _download(cache, manifest, rel, creds)
    for rel in TARBALLS.values():
        if not _cached(cache, manifest, rel):
            sha = _curl(rel + ".sha256sum", creds).decode().split()[0]
            _download(cache, manifest, rel, creds, sha256=sha)
    return {rel: manifest[rel] for rel in (*heights, *TARBALLS.values())}


# --- crop --------------------------------------------------------------------


def _has_data(ds: xr.Dataset) -> bool:
    """True if any (lat, lon) data variable has a value that is finite and not its fill value."""
    for var in ds.data_vars.values():
        if not {"lat", "lon"} <= set(var.dims):
            continue
        values = np.asarray(var.values, dtype=float)
        valid = np.isfinite(values)
        fill = var.attrs.get("_FillValue", var.attrs.get("missing_value"))
        if fill is not None:
            valid &= values != float(np.asarray(fill).ravel()[0])
        if valid.any():
            return True
    return False


def _to_box_lon(sub: xr.Dataset, box_west: float, name: str) -> xr.Dataset:
    """lon and lon_bnds in the box's convention: -180-180 if the box's west edge is negative, else
    0-360. pytools wraps longitudes only for global datasets (design doc, Decisions)."""
    if box_west < 0:
        convert, lo, hi = (lambda x: (x + 180.0) % 360.0 - 180.0), -180.0, 180.0
    else:
        convert, lo, hi = (lambda x: x % 360.0), 0.0, 360.0
    lon = sub["lon"]
    new = convert(lon.values).astype(lon.dtype)
    if len(new) > 1 and not np.all(np.diff(new) > 0):
        raise ValueError(
            f"{name}: the box crosses 180 degrees; give it in 0-360 longitudes"
        )
    attrs = dict(lon.attrs)
    if "valid_min" in attrs or "valid_max" in attrs:
        attrs["valid_min"], attrs["valid_max"] = lo, hi
    sub = sub.assign_coords(lon=("lon", new, attrs))
    if "lon_bnds" in sub:
        bnds = sub["lon_bnds"]
        sub["lon_bnds"] = (
            bnds.dims,
            convert(bnds.values).astype(bnds.dtype),
            bnds.attrs,
        )
    return sub


def _crop(src: Path, dst: Path, box: Box) -> None:
    """Write src cut to the box: every variable and attribute kept, lat/lon sliced, lon in the
    box's convention."""
    west, east, south, north = box
    with xr.open_dataset(src, decode_cf=False, mask_and_scale=False) as ds:
        if not {"lat", "lon"} <= set(ds.dims):
            raise ValueError(
                f"{src.name}: expected lat/lon dimensions, got {dict(ds.sizes)}"
            )
        lon, lat = ds["lon"].values, ds["lat"].values
        west, east = _source_lon(west, east, float(lon.max()))
        i = np.nonzero((lon >= west) & (lon <= east))[0]
        j = np.nonzero((lat >= south) & (lat <= north))[0]
        if not len(i) or not len(j):
            raise ValueError(f"{src.name}: no grid point inside the box {box}")
        sub = ds.isel(lon=slice(i[0], i[-1] + 1), lat=slice(j[0], j[-1] + 1)).load()
    if not _has_data(sub):
        raise ValueError(f"{src.name}: no valid value inside the box {box}")
    _to_box_lon(sub, box[0], src.name).to_netcdf(dst)


def _write_heights(cache: Path, work: Path, stage: Path, waves, box: Box) -> None:
    for wave in waves:
        tmp = work / f"h_{wave}.nc"
        src_path = cache / HEIGHTS_DIR / f"{wave}_fes2022.nc.xz"
        with lzma.open(src_path) as src, open(tmp, "wb") as dst:
            shutil.copyfileobj(src, dst, 1 << 20)
        _crop(tmp, stage / OUT_DIRS["h"] / f"{wave}.nc", box)
        tmp.unlink()


def _member_wave(member: tarfile.TarInfo, wanted: set[str]) -> str | None:
    name = Path(member.name).name.lower()
    if not member.isfile() or not name.endswith(".nc"):
        return None
    wave = name.removesuffix(".nc")
    wave = ALIASES.get(wave, wave)
    return wave if wave in wanted else None


def _write_currents(cache: Path, work: Path, stage: Path, waves, box: Box) -> None:
    for kind, rel in TARBALLS.items():
        done = set()
        with tarfile.open(cache / rel, "r|xz") as tar:
            for member in tar:
                wave = _member_wave(member, set(waves) - done)
                if wave is None:
                    continue
                tmp = work / f"{kind}_{wave}.nc"
                with tar.extractfile(member) as src, open(tmp, "wb") as dst:
                    shutil.copyfileobj(src, dst, 1 << 20)
                _crop(tmp, stage / OUT_DIRS[kind] / f"{wave}.nc", box)
                tmp.unlink()
                done.add(wave)
                if done == set(waves):
                    break
        if missing := set(waves) - done:
            raise RuntimeError(f"{rel} has no member for {', '.join(sorted(missing))}")


def _write_sources(stage: Path, entries: dict, waves, box: Box, margin: float) -> None:
    try:
        version = metadata.version("croco-pod")
    except metadata.PackageNotFoundError:
        version = "unknown"
    rows = "\n".join(
        f"| `{rel}` | {e['size']} | `{e['sha256']}` | {e['downloaded']} |"
        for rel, e in entries.items()
    )
    west, east, south, north = box
    (stage / "SOURCES.md").write_text(
        f"# FES tide harmonics, cropped\n\n"
        f"Written by `croco-aviso-tides` (alligator, croco-pod {version}) on "
        f"{datetime.date.today().isoformat()}. Design: `alligator/design/aviso_tides.md`.\n\n"
        f"- Waves: {' '.join(w.upper() for w in waves)}\n"
        f"- Box incl. margin {margin}°: lon {west:.4f} to {east:.4f}, "
        f"lat {south:.4f} to {north:.4f}\n"
        f"- Heights `{OUT_DIRS['h']}/`: FES2022b `ocean_tide_extrapolated`; currents "
        f"`{OUT_DIRS['u']}/`, `{OUT_DIRS['v']}/`: FES2014a. Values, units and attributes "
        f"as in the source; `lon` in the box's convention.\n"
        f"- Server: {BASE_URL}\n\n"
        f"| Remote file | Bytes | SHA-256 | Downloaded |\n|---|---|---|---|\n{rows}\n"
    )


# --- public ------------------------------------------------------------------


def fetch(
    out: str | Path,
    waves=DEFAULT_WAVES,
    *,
    grid: str | Path | None = None,
    box: Box | None = None,
    margin: float = 1.0,
    secrets: str | Path | None = None,
    cache: str | Path | None = None,
) -> dict[str, dict[str, Path]]:
    """Download FES heights and currents for the waves and write them cropped to out.

    Args:
        out: new folder for the cropped files; must not exist.
        waves: wave names, any case (e.g. "M2").
        grid: CROCO grid file; the box is the min/max of lon_rho, lat_rho.
        box: (west, east, south, north) [degrees]; exactly one of grid / box.
        margin: added on every side of the box [degrees].
        secrets: secrets file; None = <workspace>/.secrets/aviso.env.
        cache: download cache; None = <workspace>/.cache/aviso.

    Returns:
        {"M2": {"h": path, "u": path, "v": path}, ...}

    Raises:
        FileExistsError: out exists.
        FileNotFoundError: no secrets file.
        ValueError: bad wave, box or secrets file; a crop with no data.
        RuntimeError: secrets file not ignored by git; download, checksum or tarball failure.
    """
    out = Path(out)
    names = _normalize_waves(waves)
    full_box = _resolve_box(grid, box, margin)
    _source_lon(full_box[0], full_box[1], 360.0)  # FES is 0-360: check the seam now
    if out.exists():
        raise FileExistsError(f"{out} exists; pick a new folder")
    creds = _credentials(Path(secrets) if secrets else DEFAULT_SECRETS)
    cache = Path(cache) if cache else DEFAULT_CACHE

    entries = _ensure_downloads(cache, names, creds)

    out.parent.mkdir(parents=True, exist_ok=True)
    stage = Path(tempfile.mkdtemp(prefix=f".{out.name}-", dir=out.parent))
    umask = os.umask(0)
    os.umask(umask)
    stage.chmod(
        0o777 & ~umask
    )  # mkdtemp makes it 0700; give `out` a normal folder's mode
    try:
        for sub in OUT_DIRS.values():
            (stage / sub).mkdir()
        with tempfile.TemporaryDirectory(prefix="work-", dir=cache) as work:
            _write_heights(cache, Path(work), stage, names, full_box)
            _write_currents(cache, Path(work), stage, names, full_box)
        _write_sources(stage, entries, names, full_box, margin)
        stage.rename(out)
    except BaseException:
        shutil.rmtree(stage, ignore_errors=True)
        raise
    return {
        w.upper(): {k: out / d / f"{w}.nc" for k, d in OUT_DIRS.items()} for w in names
    }
