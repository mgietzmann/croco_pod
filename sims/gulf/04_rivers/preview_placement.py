"""Preview of the gulf river sources, for checking by eye before any tool is specced (see NOTES.md).

Rivers: GloFAS v4 drainage end cells (ldd = 5) inside the model box; the largest ones that together
carry 90 % of the August 2022 GloFAS flow. For each river:
1. inland direction: follow the drainage ~10 km upstream from its end cell (largest-upstream-area
   inflow at each step);
2. coastal cell: the model water cell touching land that is nearest to the end cell;
3. channel: up to two land cells cut inland from the coastal cell, each step the 4-neighbour land
   cell pointing most towards the upstream point; a channel cell may touch no water outside the
   coastal cell's 3 x 3 neighbourhood (so it never joins another water body); shorter channels are
   flagged;
4. rivers sharing a coastal cell share one channel and their flows add.
Gauged rivers (USGS, August 2022 mean) are matched to GloFAS by drainage area and shown with the
gauge flow. Splits (user, 2026-12-02): the Copper evenly over its delta-front coastal cells
(145.45-144.90W, the span of its distributary mouths in GNIS); the Knik and Matanuska, which
GloFAS joins, as two rivers at their GNIS mouths with their own USGS flows.

Outputs here: rivers_preview.png (overview + zooms), rivers_temps.png (assigned river temperature),
rivers_glacier.png (basin glacier fraction, RGI 6.0),
rivers_preview.csv, rivers_preview.txt,
rivers_preview.geojson (for real maps, e.g. geojson.io or Google Earth: sources, channel cells,
GloFAS river ends and the link to the coastal cell).
Usage: python preview_placement.py
"""

import csv
import json
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import netCDF4
import numpy as np
import xarray as xr
from scipy.ndimage import binary_dilation
from scipy.spatial import cKDTree

HERE = Path(__file__).resolve().parent
DATA = HERE.parents[2] / "data" / "rivers" / "gulf_of_alaska" / "raw"
GRID = HERE.parent / "00_grid_rest" / "croco_grd.nc"
GLACIER = (
    HERE.parents[2]
    / "data"
    / "rivers"
    / "gulf_of_alaska"
    / "glacier_fraction_glofas.nc"
)
CROP = (-158.0, -142.0, 52.0, 63.0)  # lon0, lon1, lat0, lat1 of the GloFAS crop
BOX = (-156.0, -144.0, 54.0, 61.7)
AUGUST = slice(
    "2022-08-02", "2022-09-01"
)  # records stamped at the end of each August day
SHARE = 0.90
UPSTREAM_KM = 10.0
CHANNEL_CELLS = 2
GAUGES = {  # USGS site: (name, lat, lon, drainage area km2, August 2022 mean m3/s)
    "15214000": ("Copper", 60.6717, -144.7447, 62237.5, 5381.0),
    "15281000": ("Knik", 61.5045, -149.0328, 3159.8, 778.0),
    "15284000": ("Matanuska", 61.6086, -149.0731, 5335.4, 332.0),
    "15266300": ("Kenai", 60.4775, -151.0794, 5231.8, 464.0),
}
DELTAS = {
    "Copper": ((-145.45, -144.90), (60.25, 60.50))
}  # delta front: lon, lat range (user: even spread)
USGS_TEMP = (
    HERE.parents[2]
    / "data/rivers/gulf_of_alaska/raw/usgs/dv_00010_2022-07-25_2022-09-05.json"
)
TEMP_AREAS = {
    "15290000": 160.6
}  # km2: gauges matched to a GloFAS river for their own temperature
OWN_TEMP = (
    "Kenai",
    "Matanuska",
)  # rivers whose own gauge measures temperature (+ TEMP_AREAS)
GLACIAL = 0.05  # basin glacier fraction from which a river counts as glacial
MOUTHS = {  # GNIS mouth lat, lon and source lat, lon (for the inland direction)
    "Knik": (61.4708, -149.4064, 61.4256, -148.6319),
    "Matanuska": (61.4969, -149.2697, 61.7908, -147.4853),
}
# PCRaster keypad directions; rows go south (latitude descending in the files)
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
KM = 111.2


def crop(path, var):
    ds = xr.open_dataset(path)
    la = "lat" if "lat" in ds.dims else "latitude"
    lo = "lon" if "lon" in ds.dims else "longitude"
    da = ds[var].sel({la: slice(CROP[3], CROP[2]), lo: slice(CROP[0], CROP[1])})
    return da.values, da[la].values, da[lo].values


def load():
    ldd, lat, lon = crop(DATA / "glofas_aux" / "ldd_glofas_v4_0.nc", "ldd")
    up, _, _ = crop(DATA / "glofas_aux" / "uparea_glofas_v4_0.nc", "uparea")
    q = xr.open_dataset(DATA / "glofas" / "glofas_v4_ALL.nc")["avg_dis"].sel(
        valid_time=AUGUST
    )
    qm = q.mean("valid_time").values
    assert qm.shape == ldd.shape and np.allclose(q.latitude.values, lat)
    assert np.allclose(q.longitude.values - 360, lon)
    return ldd, up / 1e6, qm, lat, lon


def downstream(ldd, j, i):
    while not (np.isnan(ldd[j, i]) or int(ldd[j, i]) == 5):
        dj, di = STEP[int(ldd[j, i])]
        j, i = j + dj, i + di
    return j, i


def upstream_point(ldd, up, j, i, lat, lon, km=UPSTREAM_KM):
    """Follow the largest-upstream-area inflow from (j, i) for ~km; returns lat, lon."""
    path = [(j, i)]
    dist = 0.0
    while dist < km:
        best = None
        for d, (dj, di) in STEP.items():
            y, x = j - dj, i - di  # neighbour that flows into (j, i) has direction d
            inside = 0 <= y < ldd.shape[0] and 0 <= x < ldd.shape[1]
            flows_in = inside and np.isfinite(ldd[y, x]) and int(ldd[y, x]) == d
            if flows_in and (best is None or up[y, x] > up[best]):
                best = (y, x)
        if best is None:
            break
        dist += KM * np.hypot(
            0.05 * (best[0] - j), 0.05 * np.cos(np.deg2rad(lat[j])) * (best[1] - i)
        )
        j, i = best
        path.append(best)
    return lat[j], lon[i], [(lat[y], lon[x]) for y, x in path]


def select(ldd, q, lat, lon):
    pits = np.argwhere(ldd == 5)
    rows = [
        (float(q[j, i]), j, i)
        for j, i in pits
        if BOX[2] <= lat[j] <= BOX[3]
        and BOX[0] <= lon[i] <= BOX[1]
        and np.nan_to_num(q[j, i]) >= 1
    ]
    rows.sort(reverse=True)
    flows = np.array([r[0] for r in rows])
    n = int(np.searchsorted(np.cumsum(flows) / flows.sum(), SHARE) + 1)
    return rows[:n], flows.sum(), len(rows)


def gauge_pits(ldd, up, lat, lon):
    """{(j, i) of the end cell: [(name, USGS flow)]} by drainage-area match near each gauge."""
    out = {}
    for name, la, lo, area, flow in GAUGES.values():
        j0, i0 = np.abs(lat - la).argmin(), np.abs(lon - lo).argmin()
        win = up[j0 - 2 : j0 + 3, i0 - 2 : i0 + 3]
        a, b = np.unravel_index(
            np.nanargmin(np.abs(np.nan_to_num(win, nan=1e12) - area)), win.shape
        )
        out.setdefault(downstream(ldd, j0 - 2 + a, i0 - 2 + b), []).append((name, flow))
    return out


def channel(cell, target, wet, lon, lat):
    """Up to CHANNEL_CELLS land cells from coastal water cell `cell` towards target (lat, lon)."""
    path, (j, i) = [], cell
    for _ in range(CHANNEL_CELLS):
        best, score = None, -2.0
        for dj, di in ((0, 1), (0, -1), (1, 0), (-1, 0)):
            y, x = j + dj, i + di
            if (
                not (0 <= y < wet.shape[0] and 0 <= x < wet.shape[1])
                or wet[y, x]
                or (y, x) in path
            ):
                continue
            others = [
                (y + a, x + b)
                for a, b in ((0, 1), (0, -1), (1, 0), (-1, 0))
                if 0 <= y + a < wet.shape[0]
                and 0 <= x + b < wet.shape[1]
                and wet[y + a, x + b]
            ]
            if any(abs(o[0] - cell[0]) > 1 or abs(o[1] - cell[1]) > 1 for o in others):
                continue  # would touch other water
            vx = (lon[y, x] - lon[j, i]) * np.cos(np.deg2rad(58))
            vy = lat[y, x] - lat[j, i]
            tx = (target[1] - lon[j, i]) * np.cos(np.deg2rad(58))
            ty = target[0] - lat[j, i]
            s = (vx * tx + vy * ty) / (np.hypot(vx, vy) * max(np.hypot(tx, ty), 1e-9))
            if s > score:
                best, score = (y, x), s
        if best is None:
            break
        path.append(best)
        j, i = best
    return path


def add_glacier_fraction(entries):
    """Basin glacier fraction (RGI 6.0, accumulated on GloFAS drainage) at each river's end cell."""
    g = xr.open_dataset(GLACIER)
    for e in entries:
        j = int(np.abs(g.lat.values - e["end"][0]).argmin())
        i = int(np.abs(g.lon.values - e["end"][1]).argmin())
        e["glacier"] = float(g.basin_glacier_frac.values[j, i])
    return entries


def gauge_temperatures():
    """{site: (name, lat, lon, August mean C)} from the saved USGS daily mean water temperature."""
    d = json.loads(USGS_TEMP.read_text())
    out = {}
    for ts in d["value"]["timeSeries"]:
        if ts["variable"]["options"]["option"][0].get("value") != "Mean":
            continue
        si = ts["sourceInfo"]
        v = [float(x["value"]) for x in ts["values"][0]["value"]
             if x["dateTime"][:7] == "2022-08" and float(x["value"]) > -90]  # fmt: skip
        geo = si["geoLocation"]["geogLocation"]
        name = (
            si["siteName"]
            .split(" R ")[0]
            .split(" C ")[0]
            .title()
            .replace("L Susitna", "Little Susitna")
        )
        out[si["siteCode"][0]["value"]] = (
            name,
            geo["latitude"],
            geo["longitude"],
            sum(v) / len(v),
        )
    return out


def assign_temperatures(entries, temps, ldd, up, lat, lon):
    """The agreed rule (NOTES.md decision 2, revised 2026-12-02): own gauge where measured (Kenai,
    Matanuska, Little Susitna); basin glacier >= 5 % the Matanuska's (glacial); the rest Willow
    Creek's (no glacier, no big lake). Adds e["temp"], e["temp_from"]."""
    own = {}
    for site, area in TEMP_AREAS.items():
        name, la, lo, t = temps[site]
        j0, i0 = np.abs(lat - la).argmin(), np.abs(lon - lo).argmin()
        win = up[j0 - 2 : j0 + 3, i0 - 2 : i0 + 3]
        a, b = np.unravel_index(
            np.nanargmin(np.abs(np.nan_to_num(win, nan=1e12) - area)), win.shape
        )
        j, i = downstream(ldd, j0 - 2 + a, i0 - 2 + b)
        own[(round(float(lat[j]), 3), round(float(lon[i]), 3))] = (name, t)
    by_name = {v[0]: v for v in temps.values()}
    for e in entries:
        key = (round(float(e["end"][0]), 3), round(float(e["end"][1]), 3))
        base = e["name"].split(" ")[0]
        if base in OWN_TEMP:
            e["temp"], e["temp_from"] = by_name[base][3], f"own gauge ({base})"
        elif key in own:
            e["temp"], e["temp_from"] = own[key][1], f"own gauge ({own[key][0]})"
        elif e["glacier"] >= GLACIAL:
            e["temp"], e["temp_from"] = (
                by_name["Matanuska"][3],
                "Matanuska (glacier >= 5 %)",
            )
        else:
            e["temp"], e["temp_from"] = (
                by_name["Willow"][3],
                "Willow Creek (glacier < 5 %)",
            )
    return entries


def split_rivers(entries, coastal, glon, glat):
    """Deltas and GloFAS-merged rivers (user, 2026-12-02): the Copper evenly over its delta-front
    coastal cells; the Knik and Matanuska as two rivers at their GNIS mouths with their own USGS flows."""
    out = []
    for e in entries:
        if e["name"] == "Copper":
            (lo0, lo1), (la0, la1) = DELTAS["Copper"]
            cells = [(j, i) for j, i in zip(*np.nonzero(coastal))
                     if lo0 <= glon[j, i] <= lo1 and la0 <= glat[j, i] <= la1]  # fmt: skip
            for j, i in cells:
                out.append({**e, "lat": glat[j, i], "lon": glon[j, i], "cell": (j, i),
                            "flow": e["flow"] / len(cells), "glofas": e["glofas"] / len(cells),
                            "name": f"Copper 1/{len(cells)}"})  # fmt: skip
        elif e["name"] == "Knik+Matanuska":
            usgs = {n: f for n, (_, _, _, _, f) in ((g[0], g) for g in GAUGES.values())}
            both = sum(usgs[n] for n in MOUTHS)
            for n, (mla, mlo, sla, slo) in MOUTHS.items():
                share = usgs[n] / both
                out.append({**e, "lat": mla, "lon": mlo, "up": (sla, slo), "name": n,
                            "flow": usgs[n], "glofas": e["glofas"] * share, "trace": [(mla, mlo), (sla, slo)]})  # fmt: skip
        else:
            out.append(e)
    return out


def main() -> None:
    ldd, up, q, lat, lon = load()
    rivers, total, n_all = select(ldd, q, lat, lon)
    gauged = gauge_pits(ldd, up, lat, lon)
    g = netCDF4.Dataset(GRID)
    g.set_auto_mask(False)
    glon, glat = g["lon_rho"][:], g["lat_rho"][:]
    wet = g["mask_rho"][:] > 0
    cross = np.array(
        [[0, 1, 0], [1, 1, 1], [0, 1, 0]], bool
    )  # land directly N, S, E or W
    coastal = wet & binary_dilation(~wet, structure=cross)
    jj, ii = np.nonzero(coastal)
    c = np.cos(np.deg2rad(58))
    tree = cKDTree(np.column_stack([glon[jj, ii] * KM * c, glat[jj, ii] * KM]))
    entries = []
    for qg, j, i in rivers:
        name, flow = "", qg
        if (j, i) in gauged:
            name = "+".join(n for n, _ in gauged[(j, i)])
            flow = sum(f for _, f in gauged[(j, i)])
        ula, ulo, trace = upstream_point(ldd, up, j, i, lat, lon)
        entries.append({"lat": lat[j], "lon": lon[i], "end": (lat[j], lon[i]), "glofas": qg, "flow": flow, "name": name,
                        "up": (ula, ulo), "trace": trace, "cell": None})  # fmt: skip
    entries = split_rivers(entries, coastal, glon, glat)
    entries = add_glacier_fraction(entries)
    entries = assign_temperatures(entries, gauge_temperatures(), ldd, up, lat, lon)
    sources = {}
    for e in entries:
        d, k = tree.query([e["lon"] * KM * c, e["lat"] * KM])
        cell = e["cell"] or (jj[k], ii[k])
        e["km"] = d
        s = sources.setdefault(cell, {"rivers": [], "flow": 0.0, "glofas": 0.0})
        s["rivers"].append(e)
        s["flow"] += e["flow"]
        s["glofas"] += e["glofas"]
    for s in sources.values():
        s["temp"] = sum(r["temp"] * r["flow"] for r in s["rivers"]) / s["flow"]
        s["glacier"] = sum(r["glacier"] * r["flow"] for r in s["rivers"]) / s["flow"]
        s["temp_from"] = "; ".join(sorted({r["temp_from"] for r in s["rivers"]}))
    short = 0
    for cell, s in sources.items():
        big = max(s["rivers"], key=lambda r: r["flow"])
        s["channel"] = channel(cell, big["up"], wet, glon, glat)
        short += len(s["channel"]) < CHANNEL_CELLS
    write_outputs(sources, glon, glat, wet, total, n_all, len(rivers), short)


def write_outputs(sources, glon, glat, wet, total, n_all, n_sel, short):
    rows = sorted(sources.items(), key=lambda kv: -kv[1]["flow"])
    with open(HERE / "rivers_preview.csv", "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["rank", "flow_m3s", "glofas_m3s", "names", "n_rivers", "coast_j", "coast_i",
                    "coast_lat", "coast_lon", "channel_cells", "head_lat", "head_lon", "max_km_end_to_coast", "temp_C", "temp_from", "glacier_pct"])  # fmt: skip
        for r, (cell, s) in enumerate(rows, 1):
            head = s["channel"][-1] if s["channel"] else cell
            names = "+".join(x["name"] for x in s["rivers"] if x["name"])
            w.writerow([r, f"{s['flow']:.1f}", f"{s['glofas']:.1f}", names, len(s["rivers"]), cell[0], cell[1],
                        f"{glat[cell]:.3f}", f"{glon[cell]:.3f}", len(s["channel"]), f"{glat[head]:.3f}",
                        f"{glon[head]:.3f}", f"{max(x['km'] for x in s['rivers']):.1f}", f"{s['temp']:.1f}", s["temp_from"], f"{100 * s['glacier']:.1f}"])  # fmt: skip
    flows = np.array([s["flow"] for _, s in rows])
    txt = [
        f"GloFAS end cells in the box with Aug mean >= 1 m3/s: {n_all}, total {total:.0f} m3/s",
        (
            f"selected (largest carrying {SHARE:.0%} of that): {n_sel} rivers -> {len(rows)} sources "
            f"(coastal cells); flow after USGS replacement {flows.sum():.0f} m3/s"
        ),
        f"channels shorter than {CHANNEL_CELLS} cells (no room without touching other water): {short}",
        (
            f"farthest GloFAS end cell from its coastal cell: "
            f"{max(x['km'] for _, s in rows for x in s['rivers']):.1f} km"
        ),
        "largest 15 sources: flow m3/s (GloFAS), names, coastal cell lat/lon, channel cells",
    ]
    for cell, s in rows[:15]:
        names = "+".join(x["name"] for x in s["rivers"] if x["name"]) or "-"
        txt.append(f"   {s['flow']:7.0f} ({s['glofas']:6.0f})  {names:18s} {glat[cell]:.3f}N {glon[cell]:.3f}  "
                   f"{len(s['channel'])}  ({len(s['rivers'])} river{'s' if len(s['rivers']) > 1 else ''})")  # fmt: skip
    (HERE / "rivers_preview.txt").write_text("\n".join(txt) + "\n")
    print("\n".join(txt))
    figure(rows, glon, glat, wet)
    figure_temps(rows, glon, glat, wet)
    figure_glacier(rows, glon, glat, wet)
    geojson(rows, glon, glat)


def figure(rows, glon, glat, wet):
    views = {
        "whole box": (-156.0, -144.0, 54.0, 61.7),
        "Cook Inlet": (-154.5, -149.0, 59.0, 61.7),
        "Prince William Sound + Copper River": (-149.0, -144.0, 59.7, 61.4),
        "Kodiak + Shelikof": (-156.0, -151.5, 56.5, 59.2),
    }
    fig, axs = plt.subplots(2, 2, figsize=(16, 14))
    fmax = max(s["flow"] for _, s in rows)
    chan = np.zeros(wet.shape, bool)
    for _, s in rows:
        for c in s["channel"]:
            chan[c] = True
    for ax, (title, (x0, x1, y0, y1)) in zip(axs.ravel(), views.items()):
        ax.pcolormesh(
            glon,
            glat,
            np.where(wet, 1.0, 0.0),
            cmap="Greys_r",
            vmin=-0.4,
            vmax=1.6,
            shading="auto",
        )
        ax.pcolormesh(
            glon,
            glat,
            np.where(chan, 1.0, np.nan),
            cmap="autumn",
            vmin=0,
            vmax=1,
            shading="auto",
        )
        for cell, s in rows:
            for r in s["rivers"]:
                tr = np.array(r["trace"])
                ax.plot(tr[:, 1], tr[:, 0], color="tab:blue", lw=0.8)
                ax.plot(
                    [r["lon"], glon[cell]],
                    [r["lat"], glat[cell]],
                    color="tab:blue",
                    lw=0.5,
                    ls=":",
                )
            head = s["channel"][-1] if s["channel"] else cell
            ax.scatter(glon[head], glat[head], s=8 + 900 * np.sqrt(s["flow"] / fmax), facecolor="none",
                       edgecolor="tab:blue", linewidth=1.2, zorder=4)  # fmt: skip
            if (
                x0 < glon[head] < x1
                and y0 < glat[head] < y1
                and s["flow"] >= (100 if title == "whole box" else 20)
            ):
                names = "+".join(x["name"] for x in s["rivers"] if x["name"])
                ax.annotate(f"{s['flow']:.0f}{' ' + names if names else ''}", (glon[head], glat[head]),
                            fontsize=7, xytext=(4, 3), textcoords="offset points")  # fmt: skip
        ax.set_xlim(x0, x1)
        ax.set_ylim(y0, y1)
        ax.set_aspect(1 / np.cos(np.deg2rad(0.5 * (y0 + y1))))
        ax.set_title(title, fontsize=10)
    fig.suptitle(
        "River sources (August 2022 mean, m³/s): circle area ~ flow, at the channel head; yellow = "
        "channel cells cut into land;\nblue lines = GloFAS river (last ~10 km), dotted = GloFAS end "
        "cell to model coastal cell; light grey = model water, dark grey = land",
        fontsize=10,
    )
    fig.tight_layout()
    fig.savefig(HERE / "rivers_preview.png", dpi=90)
    plt.close(fig)


def figure_temps(rows, glon, glat, wet):
    """Sources coloured by assigned August-mean river temperature; marker shape = where it comes from."""
    views = {
        "whole box": (-156.0, -144.0, 54.0, 61.7),
        "Cook Inlet": (-154.5, -149.0, 59.0, 61.7),
        "Prince William Sound + Copper River": (-149.0, -144.0, 59.7, 61.4),
        "Kodiak + Shelikof": (-156.0, -151.5, 56.5, 59.2),
    }
    marker = {"own gauge": "o", "Matanuska": "s", "Willow": "^"}
    fmax = max(s["flow"] for _, s in rows)
    fig, axs = plt.subplots(2, 2, figsize=(16, 14))
    for ax, (title, (x0, x1, y0, y1)) in zip(axs.ravel(), views.items()):
        ax.pcolormesh(
            glon,
            glat,
            np.where(wet, 1.0, 0.0),
            cmap="Greys_r",
            vmin=-0.4,
            vmax=1.6,
            shading="auto",
        )
        for cell, s in rows:
            head = s["channel"][-1] if s["channel"] else cell
            m = next(
                (v for k, v in marker.items() if s["temp_from"].startswith(k)), "D"
            )
            sc = ax.scatter(glon[head], glat[head], s=20 + 600 * np.sqrt(s["flow"] / fmax), c=[s["temp"]],
                            cmap="coolwarm", vmin=6, vmax=12.5, marker=m, edgecolor="k", linewidth=0.4, zorder=4)  # fmt: skip
            if (
                x0 < glon[head] < x1
                and y0 < glat[head] < y1
                and s["flow"] >= (200 if title == "whole box" else 30)
            ):
                ax.annotate(
                    f"{s['temp']:.1f}°",
                    (glon[head], glat[head]),
                    fontsize=7,
                    xytext=(4, 3),
                    textcoords="offset points",
                )
        ax.set_xlim(x0, x1)
        ax.set_ylim(y0, y1)
        ax.set_aspect(1 / np.cos(np.deg2rad(0.5 * (y0 + y1))))
        ax.set_title(title, fontsize=10)
    fig.colorbar(sc, ax=axs, shrink=0.5, label="August-mean river temperature (°C)")
    for k, m in marker.items():
        axs[0, 0].scatter(
            [],
            [],
            marker=m,
            c="grey",
            label={"Matanuska (glacial": "Matanuska series (glacial, unmeasured)"}.get(
                k, k
            ),
        )
    axs[0, 0].legend(fontsize=8, loc="lower left")
    fig.suptitle(
        "River temperature by the agreed rule (NOTES.md decision 2); size ~ flow",
        fontsize=11,
    )
    fig.savefig(HERE / "rivers_temps.png", dpi=90)
    plt.close(fig)


def figure_glacier(rows, glon, glat, wet):
    """Sources coloured by basin glacier fraction (flow-weighted when rivers share a cell)."""
    views = {
        "whole box": (-156.0, -144.0, 54.0, 61.7),
        "Cook Inlet": (-154.5, -149.0, 59.0, 61.7),
        "Prince William Sound + Copper River": (-149.0, -144.0, 59.7, 61.4),
        "Kodiak + Shelikof": (-156.0, -151.5, 56.5, 59.2),
    }
    fmax = max(s["flow"] for _, s in rows)
    fig, axs = plt.subplots(2, 2, figsize=(16, 14))
    for ax, (title, (x0, x1, y0, y1)) in zip(axs.ravel(), views.items()):
        ax.pcolormesh(
            glon,
            glat,
            np.where(wet, 1.0, 0.0),
            cmap="Greys_r",
            vmin=-0.4,
            vmax=1.6,
            shading="auto",
        )
        for cell, s in rows:
            head = s["channel"][-1] if s["channel"] else cell
            sc = ax.scatter(glon[head], glat[head], s=20 + 600 * np.sqrt(s["flow"] / fmax), c=[100 * s["glacier"]],
                            cmap="Blues", vmin=0, vmax=50, edgecolor="k", linewidth=0.4, zorder=4)  # fmt: skip
            if (
                x0 < glon[head] < x1
                and y0 < glat[head] < y1
                and s["flow"] >= (200 if title == "whole box" else 30)
            ):
                ax.annotate(
                    f"{100 * s['glacier']:.0f}%",
                    (glon[head], glat[head]),
                    fontsize=7,
                    xytext=(4, 3),
                    textcoords="offset points",
                )
        ax.set_xlim(x0, x1)
        ax.set_ylim(y0, y1)
        ax.set_aspect(1 / np.cos(np.deg2rad(0.5 * (y0 + y1))))
        ax.set_title(title, fontsize=10)
    fig.colorbar(sc, ax=axs, shrink=0.5, label="basin glacier fraction (%), RGI 6.0")
    fig.suptitle(
        "Share of each river's basin covered by glacier; size ~ flow", fontsize=11
    )
    fig.savefig(HERE / "rivers_glacier.png", dpi=90)
    plt.close(fig)


def cell_polygon(glon, glat, j, i):
    """Corners of rho cell (j, i), from the midpoints to its neighbours."""
    lo, la = glon[j, i], glat[j, i]
    dx = (
        0.5
        * abs(glon[j, min(i + 1, glon.shape[1] - 1)] - glon[j, max(i - 1, 0)])
        / 2
        * 2
    )
    dy = (
        0.5
        * abs(glat[min(j + 1, glat.shape[0] - 1), i] - glat[max(j - 1, 0), i])
        / 2
        * 2
    )
    ring = [(lo - dx / 2, la - dy / 2), (lo + dx / 2, la - dy / 2), (lo + dx / 2, la + dy / 2),
            (lo - dx / 2, la + dy / 2), (lo - dx / 2, la - dy / 2)]  # fmt: skip
    return [[round(x, 5), round(y, 5)] for x, y in ring]


def geojson(rows, glon, glat):
    feats = []
    for rank, (cell, s) in enumerate(rows, 1):
        head = s["channel"][-1] if s["channel"] else cell
        names = "+".join(x["name"] for x in s["rivers"] if x["name"])
        props = {"kind": "source", "rank": rank, "flow_m3s": round(s["flow"], 1),
                 "glofas_m3s": round(s["glofas"], 1), "names": names, "n_rivers": len(s["rivers"]),
                 "channel_cells": len(s["channel"]), "temp_C": round(s["temp"], 1), "temp_from": s["temp_from"], "glacier_pct": round(100 * s["glacier"], 1)}  # fmt: skip
        pt = [round(float(glon[head]), 5), round(float(glat[head]), 5)]
        feats.append(
            {
                "type": "Feature",
                "properties": props,
                "geometry": {"type": "Point", "coordinates": pt},
            }
        )
        for c in s["channel"]:
            feats.append({"type": "Feature", "properties": {"kind": "channel cell", "rank": rank},
                          "geometry": {"type": "Polygon", "coordinates": [cell_polygon(glon, glat, *c)]}})  # fmt: skip
        for r in s["rivers"]:
            line = [[round(float(lo), 5), round(float(la), 5)] for la, lo in r["trace"]]
            feats.append({"type": "Feature", "properties": {"kind": "GloFAS river (last ~10 km)", "rank": rank,
                          "glofas_m3s": round(r["glofas"], 1)},
                          "geometry": {"type": "LineString", "coordinates": line[::-1]}})  # fmt: skip
            link = [[round(float(r["lon"]), 5), round(float(r["lat"]), 5)], pt]
            feats.append({"type": "Feature", "properties": {"kind": "end cell to source", "rank": rank,
                          "km": round(r["km"], 1)}, "geometry": {"type": "LineString", "coordinates": link}})  # fmt: skip
    (HERE / "rivers_preview.geojson").write_text(
        json.dumps({"type": "FeatureCollection", "features": feats})
    )


if __name__ == "__main__":
    main()
