"""Model sea level vs NOAA tide gauges, gulf_2km copy of sims/gulf/01_tides/01a_barotropic/noaa_compare.py.

gulf_2km changes: grid = the run's own grid (croco.in, carved h), cache = the 4 km folder's
(read only: the August 2022 month files, so nothing is fetched).


Fetches (once, cached in noaa/) for every NOAA water-level station in the model box:
- hourly observed water level (product hourly_height, verified), datum MSL, GMT;
- NOAA's tide prediction for the same hours (product predictions, MSL), to separate the weather
  part (observed - prediction) from the tide.
The model cell for a station is the nearest one that is wet in >= 95 % of the hourly records.
Compared over hours 36-240 (after the 1-day tide ramp).

Outputs in the run folder: noaa_compare.txt, noaa_compare.png.
Usage: python noaa_compare.py RUN_DIR GRID (relative to RUN_DIR)
"""

import datetime
import json
import sys
import urllib.parse
import urllib.request
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import netCDF4
import numpy as np

SCRIPT = Path(__file__).resolve().parent
RUN = Path(sys.argv[1]).resolve()
GRID = RUN / sys.argv[2]
CACHE = SCRIPT.parents[1] / "gulf" / "01_tides" / "01a_barotropic" / "noaa"
API = "https://api.tidesandcurrents.noaa.gov/api/prod/datagetter"
MDAPI = "https://api.tidesandcurrents.noaa.gov/mdapi/prod/webapi/stations.json?type=waterlevels"
UA = "croco-pod-research/0.1"
BOX = (-156.0, -144.0, 54.0, 61.7)
ORIGIN = datetime.datetime(1900, 1, 1)
SKIP_H = 36
WET_FRACTION = 0.95
SEARCH_KM = 25.0


def get_json(url):
    req = urllib.request.Request(url, headers={"User-Agent": UA})
    with urllib.request.urlopen(req, timeout=60) as r:
        return json.load(r)


def stations():
    path = CACHE / "stations.json"
    if not path.exists():
        raise SystemExit(f"not cached: {path} (gulf_2km copy fetches nothing)")
    w, e, s, n = BOX
    data = json.loads(path.read_text())["stations"]
    return [x for x in data if s <= x["lat"] <= n and w <= x["lng"] <= e]


def series(station, product, begin, end):
    """{datetime: value [m]} for one station and product, cached."""
    path = CACHE / f"{station}_{product}_{begin}_{end}.json"
    if not path.exists():
        q = {
            "product": product, "station": station, "begin_date": begin, "end_date": end,
            "datum": "MSL", "units": "metric", "time_zone": "gmt", "format": "json",
            "application": UA,
        }  # fmt: skip
        if product == "predictions":
            q["interval"] = "h"
        raise SystemExit(f"not cached: {path} (gulf_2km copy fetches nothing)")
    raw = json.loads(path.read_text())
    rows = raw.get("data") or raw.get("predictions") or []
    out = {}
    for r in rows:
        if r.get("v", "") != "":
            out[datetime.datetime.strptime(r["t"], "%Y-%m-%d %H:%M")] = float(r["v"])
    return out, raw.get("error")


def model_cell(grid, wet, lat, lon):
    """Nearest cell wet in >= WET_FRACTION of records, within SEARCH_KM; (j, i, km) or None."""
    km = np.hypot(
        (grid["lat_rho"] - lat) * 111.2,
        (grid["lon_rho"] - lon) * 111.2 * np.cos(np.deg2rad(lat)),
    )
    km = np.where((grid["mask_rho"] > 0) & (wet >= WET_FRACTION), km, np.inf)
    j, i = np.unravel_index(np.argmin(km), km.shape)
    return (j, i, km[j, i]) if km[j, i] <= SEARCH_KM else None


def stats(model, ref):
    ok = np.isfinite(model) & np.isfinite(ref)
    m, r = model[ok], ref[ok]
    corr = {s: np.corrcoef(np.roll(r, s), m)[0, 1] for s in range(-3, 4)}
    lag = max(corr, key=corr.get)
    return {
        "n": int(ok.sum()), "range_m": m.max() - m.min(), "range_r": r.max() - r.min(),
        "std": m.std() / r.std(), "rms": np.sqrt(np.mean((m - r) ** 2)), "lag": lag,
        "corr": corr[lag],
    }  # fmt: skip


def main() -> None:
    g = netCDF4.Dataset(GRID)
    g.set_auto_mask(False)
    grid = {k: g[k][:] for k in ("h", "mask_rho", "lon_rho", "lat_rho")}
    d = netCDF4.Dataset(RUN / "croco_his.nc")
    d.set_auto_mask(False)
    secs = d["time"][:]
    times = [ORIGIN + datetime.timedelta(seconds=round(float(s))) for s in secs]
    hours = (secs - secs[0]) / 3600
    zeta = d["zeta"][:].astype(float)
    wet = (np.abs(zeta) < 900).mean(axis=0)
    zeta[np.abs(zeta) > 900] = np.nan
    begin, end = "20220801", "20220831"  # gulf_2km: the cached month files
    after = hours >= SKIP_H

    lines = [
        f"Model run: {RUN.name}; NOAA hourly_height (verified) and predictions, MSL, GMT; "
        f"hours {SKIP_H}-{hours[-1]:.0f}.",
        "range = max - min; std ratio = model/ref; lag > 0: model later (h); weather = std of "
        "observed - NOAA prediction.",
    ]
    sts = sorted(stations(), key=lambda s: s["lat"])
    fig, axs = plt.subplots(len(sts), 1, figsize=(12, 2.1 * len(sts)), sharex=True)
    for ax, st in zip(np.atleast_1d(axs), sts):
        obs, err = series(st["id"], "hourly_height", begin, end)
        pred, _ = series(st["id"], "predictions", begin, end)
        o = np.array([obs.get(t, np.nan) for t in times])
        p = np.array([pred.get(t, np.nan) for t in times])
        cell = model_cell(grid, wet, st["lat"], st["lng"])
        head = f"{st['name']} ({st['id']})"
        if cell is None or np.isfinite(o).sum() == 0:
            why = "no model cell wet enough nearby" if cell is None else f"no observations ({err})"
            lines.append(f"{head}: skipped, {why}")
            continue
        j, i, km = cell
        m = zeta[:, j, i]
        so, sp = stats(m[after], o[after]), stats(m[after], p[after])
        weather = np.nanstd((o - p)[after])
        lines.append(
            f"{head}: model cell {km:.1f} km away, h {grid['h'][j, i]:.0f} m, wet "
            f"{100 * wet[j, i]:.0f} %\n"
            f"   vs observed  : range {so['range_m']:.2f} / {so['range_r']:.2f} m, std ratio "
            f"{so['std']:.2f}, rms {so['rms']:.2f} m, lag {so['lag']:+d} h, corr {so['corr']:.3f} "
            f"(n {so['n']})\n"
            f"   vs prediction: range {sp['range_m']:.2f} / {sp['range_r']:.2f} m, std ratio "
            f"{sp['std']:.2f}, rms {sp['rms']:.2f} m, lag {sp['lag']:+d} h, corr {sp['corr']:.3f}; "
            f"weather {weather:.2f} m"
        )
        ax.plot(hours, o, color="k", lw=1.2, label="observed")
        ax.plot(hours, p, color="0.6", lw=1, ls="--", label="NOAA prediction")
        ax.plot(hours, m, color="C0", lw=1, label="model")
        ax.axvline(SKIP_H, color="k", lw=0.5, ls=":")
        ax.set_ylabel("m (MSL)")
        ax.set_title(f"{head}, model cell {km:.1f} km away", fontsize=9, loc="left")
    np.atleast_1d(axs)[0].legend(loc="upper right", fontsize=8)
    np.atleast_1d(axs)[-1].set_xlabel("hours after 2022-08-01 00:00 UTC")
    fig.tight_layout()
    fig.savefig(RUN / "noaa_compare.png", dpi=110)
    (RUN / "noaa_compare.txt").write_text("\n".join(lines) + "\n")
    print("\n".join(lines))


if __name__ == "__main__":
    main()
