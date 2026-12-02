"""Check a HRRR-AK bulk file's winds against NOAA NDBC buoys (the hand check in
alligator/design/hrrr_ak.md, Tests).

Buoy: NDBC historical standard meteorological data (stdmet, 2022), WDIR (degrees true, the direction
the wind comes FROM) and WSPD (m/s, ~8-min average, anemometer ~4 m above the sea). Model: uwnd, vwnd
at the nearest wet grid cell (grid not rotated: u east, v north), 10 m.
Speeds differ by height (4 m vs 10 m); a rotation sign error shows as a mean direction offset of
2 x (lon - 225 deg), e.g. ~26 deg at 148W.

Usage: python check_buoys.py BULK_FILE GRID_FILE   -> prints a table; downloads cached in raw/ndbc/
"""

import datetime
import gzip
import sys
import urllib.request
from pathlib import Path

import netCDF4
import numpy as np

HERE = Path(__file__).resolve().parent
RAW = HERE / "raw" / "ndbc"
UA = "croco-pod-research/0.1"
URL = "https://www.ndbc.noaa.gov/data/historical/stdmet/{id}h{year}.txt.gz"
BUOYS = {  # id: (lat, lon, name), from activestations.xml
    "46001": (56.296, -148.027, "western gulf, deep"),
    "46078": (55.561, -152.599, "Albatross Bank"),
    "46077": (57.869, -154.211, "Shelikof Strait"),
    "46108": (59.598, -151.828, "lower Cook Inlet"),
    "46076": (59.508, -148.005, "Cape Cleare"),
    "46061": (60.231, -146.840, "Seal Rocks"),
    "46060": (60.571, -146.795, "West Orca Bay (PWS)"),
    "46081": (60.802, -148.283, "western PWS"),
}
ORIGIN = datetime.datetime(1900, 1, 1)


def buoy_series(sid: str, year: int) -> dict:
    path = RAW / f"{sid}h{year}.txt.gz"
    if not path.exists():
        req = urllib.request.Request(
            URL.format(id=sid, year=year), headers={"User-Agent": UA}
        )
        with urllib.request.urlopen(req, timeout=120) as r:
            path.write_bytes(r.read())
    out = {}
    with gzip.open(path, "rt") as fh:
        for line in fh:
            if line.startswith("#"):
                continue
            f = line.split()
            t = datetime.datetime(*(int(x) for x in f[:5]))
            wdir, wspd = float(f[5]), float(f[6])
            if (
                t.minute == 50 and wdir < 999 and wspd < 99
            ):  # hourly (hh:50), not missing
                out[t + datetime.timedelta(minutes=10)] = (wdir, wspd)
    return out


def from_direction(u, v):
    return (270.0 - np.degrees(np.arctan2(v, u))) % 360.0


def main() -> None:
    bulk, grid = sys.argv[1], sys.argv[2]
    g = netCDF4.Dataset(grid)
    g.set_auto_mask(False)
    lon, lat, mask = g["lon_rho"][:], g["lat_rho"][:], g["mask_rho"][:]
    d = netCDF4.Dataset(bulk)
    d.set_auto_mask(False)
    times = [ORIGIN + datetime.timedelta(days=float(x)) for x in d["bulk_time"][:]]
    times = [
        t.replace(second=0, microsecond=0)
        + datetime.timedelta(minutes=round(t.second / 60))
        for t in times
    ]
    print(
        "buoy  name                   n    mean dir diff  rms dir diff  speed model/buoy  corr speed"
    )
    for sid, (la, lo, name) in BUOYS.items():
        km = np.hypot((lat - la) * 111.2, (lon - lo) * 111.2 * np.cos(np.deg2rad(la)))
        j, i = np.unravel_index(np.argmin(np.where(mask > 0, km, np.inf)), km.shape)
        obs = buoy_series(sid, times[0].year)
        rows = [(k, obs[t]) for k, t in enumerate(times) if t in obs]
        if len(rows) < 24:
            print(f"{sid} {name:22s} too few records ({len(rows)})")
            continue
        k = np.array([r[0] for r in rows])
        wdir = np.array([r[1][0] for r in rows])
        wspd = np.array([r[1][1] for r in rows])
        u, v = d["uwnd"][k, j, i], d["vwnd"][k, j, i]
        msp = np.hypot(u, v)
        ok = (wspd > 3) & (msp > 3)  # direction is meaningless in light winds
        diff = (from_direction(u, v)[ok] - wdir[ok] + 180) % 360 - 180
        mean = np.degrees(np.angle(np.mean(np.exp(1j * np.radians(diff)))))
        print(f"{sid} {name:22s} {ok.sum():4d}   {mean:+7.1f} deg     {np.sqrt(np.mean(diff**2)):6.1f} deg"
              f"      {msp.mean() / wspd.mean():5.2f}          {np.corrcoef(msp, wspd)[0, 1]:5.2f}"
              f"   (cell {km[j, i]:.1f} km away)")  # fmt: skip


if __name__ == "__main__":
    main()
