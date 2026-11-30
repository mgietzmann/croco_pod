"""Download and unpack the bathymetry sources listed in sources.py into raw/.

Safe to rerun: files already present and verified are skipped. Checksums:
- Wayback files are checked against the SHA-1 the archive reports.
- Other files: size and SHA-256 are recorded in raw/manifest.json on first download
  and checked on every later run (so a silently changed upstream file is caught).

Usage: python fetch.py
"""

import base64
import hashlib
import json
import shutil
import urllib.request
import zipfile
from pathlib import Path

from sources import (
    COOPS_DATUMS_URL,
    COOPS_STATIONS_URL,
    DOWNLOADS,
    ETOPO_SID_URL,
    ETOPO_TILES,
    ETOPO_URL,
    GRID_BOX,
    RAW,
)

USER_AGENT = "croco-bathy-fetch/1.0"
MANIFEST = RAW / "manifest.json"


def download(url: str, dest: Path) -> None:
    """Download url to dest via a .part file, so an interrupted run leaves no half file."""
    if dest.exists():
        return
    dest.parent.mkdir(parents=True, exist_ok=True)
    part = dest.with_suffix(dest.suffix + ".part")
    print(f"downloading {url}\n  -> {dest}")
    req = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
    with urllib.request.urlopen(req, timeout=120) as r, open(part, "wb") as f:
        shutil.copyfileobj(r, f, length=1 << 20)
    part.rename(dest)


def digests(path: Path) -> tuple[str, str]:
    """Return (SHA-1 base32, SHA-256 hex) of a file."""
    sha1, sha256 = hashlib.sha1(), hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            sha1.update(chunk)
            sha256.update(chunk)
    return base64.b32encode(sha1.digest()).decode(), sha256.hexdigest()


def verify(path: Path, manifest: dict, sha1_b32: str | None = None) -> None:
    """Check a file against the Wayback SHA-1 and/or the manifest; record it if new."""
    b32, sha256 = digests(path)
    if sha1_b32 and b32 != sha1_b32:
        raise SystemExit(f"{path.name}: SHA-1 {b32} != expected {sha1_b32}")
    key = str(path.relative_to(RAW))
    entry = {"bytes": path.stat().st_size, "sha256": sha256}
    old = manifest.get(key)
    if old and old != entry:
        raise SystemExit(f"{key}: differs from manifest {old} (now {entry})")
    manifest[key] = entry
    print(f"ok  {key}  {entry['bytes'] / 1e6:.1f} MB")


def unzip(archive: Path, dest: Path, member: str | None = None) -> None:
    """Extract an archive (or one member of it) into dest, once."""
    marker = dest / ".unpacked"
    if marker.exists():
        return
    dest.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(archive) as z:
        if member:
            z.extract(member, dest)
        else:
            z.extractall(dest)
    marker.touch()


def fetch_tide_datums(manifest: dict) -> None:
    """Station list, then one datums file per station inside GRID_BOX (raw/tides/)."""
    stations_file = RAW / "tides" / "stations.json"
    download(COOPS_STATIONS_URL, stations_file)
    verify(stations_file, manifest)
    stations = json.loads(stations_file.read_text())["stations"]
    inside = [
        s
        for s in stations
        if GRID_BOX["west"] <= float(s["lng"]) <= GRID_BOX["east"]
        and GRID_BOX["south"] <= float(s["lat"]) <= GRID_BOX["north"]
    ]
    for s in inside:
        dest = RAW / "tides" / "datums" / f"{s['id']}.json"
        download(COOPS_DATUMS_URL.format(id=s["id"]), dest)
        verify(dest, manifest)
    print(f"tide datums: {len(inside)} stations in the grid box")


def main() -> None:
    manifest = json.loads(MANIFEST.read_text()) if MANIFEST.exists() else {}

    for name, src in DOWNLOADS.items():
        archive = RAW / name / src["file"]
        download(src["url"], archive)
        verify(archive, manifest, src.get("sha1_b32"))
        if "inner" in src:  # zip inside a zip: pull the inner one out, then unpack it
            unzip(archive, RAW / name / "inner", src["inner"])
            unzip(RAW / name / "inner" / src["inner"], RAW / name / "grid")
        else:
            unzip(archive, RAW / name / "grid")

    for tile in ETOPO_TILES:
        tif = RAW / "etopo" / f"ETOPO_2022_v1_15s_{tile}_surface.tif"
        download(ETOPO_URL.format(tile=tile), tif)
        verify(tif, manifest)
        sid = RAW / "etopo_sid" / f"ETOPO_2022_v1_15s_{tile}_surface_sid.tif"
        download(ETOPO_SID_URL.format(tile=tile), sid)
        verify(sid, manifest)

    fetch_tide_datums(manifest)

    MANIFEST.write_text(json.dumps(manifest, indent=2, sort_keys=True) + "\n")
    print(f"manifest: {MANIFEST}")


if __name__ == "__main__":
    main()
