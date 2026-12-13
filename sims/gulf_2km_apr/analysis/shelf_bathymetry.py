"""Does the shape of the sea floor explain where the April shelf is stratified? Plan: ../NOTES.md,
"Analysis: bathymetry and stratification on the shelf".

Shelf cells (h <= 200 m, dry <= 10 % of hours) of 04c + 04d, as cook_stratification.py --whole. For each
cell, from the model's own (smoothed) bathymetry h:
- depth h;
- slope |grad h| [m/km] (centred differences with pm, pn);
- trough index: h minus h smoothed with a Gaussian of SMOOTH_KM (normalised over water cells, so the coast
  does not pull it): > 0 a trough or gully, < 0 a bank or rise;
- plain: slope < FLAT and PLAIN_H[0] <= h <= PLAIN_H[1].
Against the bottom - surface sigma difference (month, neaps, springs as before): median and share > 0.5
kg/m3 in bins of each, also within Simpson-Hunter classes (log10(h/U^3) < 2.7, 2.7-3.2, >= 3.2), since h
is part of h/U^3 and the question is whether the form of the bottom adds anything.

Also: the same share by depth in the initial state (the reanalysis the month starts from).

With --aug: the same for the August 2 km month (sims/gulf_2km 04c Aug 1-10, 04d Aug 11-21, 04e Aug 22-30;
springs Aug 10-13, neaps Aug 18-21 from the FES synthesis) -> sims/gulf_2km/analysis/shelf_bathymetry_aug.*

Usage: python shelf_bathymetry.py [--aug] -> shelf_bathymetry.txt, shelf_bathymetry_maps.png, shelf_bathymetry_bins.png
"""

import sys
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import netCDF4
import numpy as np
from scipy.ndimage import gaussian_filter

import cook_stratification as cs

HERE = Path(__file__).resolve().parent
SMOOTH_KM = 12.5  # Gaussian sigma; ~25 km across: the scale of the banks and troughs
FLAT = 1.0  # [m/km] slope below which a cell counts as flat
PLAIN_H = (50.0, 150.0)
SH_CLASSES = [(-np.inf, 2.7, "SH < 2.7"), (2.7, 3.2, "2.7-3.2"), (3.2, np.inf, "SH >= 3.2")]
PERIODS = {"month": (0, None), "neaps": cs.NEAPS, "springs": cs.SPRINGS}
OUT, NAME, LABEL = HERE, "shelf_bathymetry", "April 2022"
INITIAL = cs.RIV / "sources_2022-04/croco_ini_rivers.nc"


def august():
    """Point cs and this script at the August 2 km month."""
    global OUT, NAME, LABEL, INITIAL, PERIODS
    riv = HERE.parents[1] / "gulf_2km/04_rivers"
    day = 86400.0
    t0 = (np.datetime64("2022-08-01") - np.datetime64("1900-01-01")) / np.timedelta64(1, "s")
    cs.RUNS = [riv / "04c_15days", riv / "04d_aug11-22", riv / "04e_aug22-31"]
    cs.RUN_TMAX = {cs.RUNS[0]: t0 + 10 * day, cs.RUNS[1]: t0 + 21 * day}
    cs.GRID = riv / "sources_2022-08b/croco_grd_rivers.nc"
    cs.NEAPS, cs.SPRINGS = (17, 21), (9, 13)
    PERIODS = {"month": (0, None), "neaps": cs.NEAPS, "springs": cs.SPRINGS}
    OUT, NAME, LABEL = HERE.parents[1] / "gulf_2km/analysis", "shelf_bathymetry_aug", "August 2022"
    INITIAL = riv / "sources_2022-08b/croco_ini_rivers.nc"
    OUT.mkdir(exist_ok=True)


def initial_by_depth(h, shelf_all):
    with netCDF4.Dataset(INITIAL) as d:
        d.set_auto_mask(False)
        T, S = d["temp"][0][[0, -1]], d["salt"][0][[0, -1]]
    sg = cs.rho_unesco(T, S)
    dsg = (sg[0] - sg[1])[1:-1, 1:-1]
    L = [f"Initial state ({INITIAL.name}, from GLORYS): % with bottom - surface sigma > {cs.DSIG}, median, by depth"]
    for a in range(0, 200, 25):
        v = dsg[shelf_all & (h >= a) & (h < a + 25.01)]
        L.append(f"    {a:3d}-{a + 25:3d} m  {100 * (v > cs.DSIG).mean():4.0f} %  {np.median(v):5.2f}  ({v.size})")
    return L


def bathymetry(D):
    with netCDF4.Dataset(cs.GRID) as g:
        g.set_auto_mask(False)
        h, pm, pn, mask = g["h"][:], g["pm"][:], g["pn"][:], g["mask_rho"][:] > 0
    dx_km, dy_km = 1e-3 / pm, 1e-3 / pn
    dhdx = np.gradient(h, axis=1) / dx_km
    dhdy = np.gradient(h, axis=0) / dy_km
    slope = np.hypot(dhdx, dhdy)
    slope[~mask] = np.nan
    cell_km = float(np.sqrt(np.median(dx_km * dy_km)))
    w = mask.astype(float)
    num = gaussian_filter(np.where(mask, h, 0.0), SMOOTH_KM / cell_km, mode="nearest")
    den = gaussian_filter(w, SMOOTH_KM / cell_km, mode="nearest")
    trough = np.where(mask, h - num / np.maximum(den, 1e-6), np.nan)
    sl = (slice(1, h.shape[0] - 1), slice(1, h.shape[1] - 1))  # as cs.box_indices with BOX None
    return slope[sl], trough[sl], cell_km


def binned(x, dsig, sel, edges):
    rows = []
    for a, b in zip(edges[:-1], edges[1:]):
        m = sel & (x >= a) & (x < b) & np.isfinite(dsig)
        n = int(m.sum())
        if n < 30:
            rows.append((a, b, n, np.nan, np.nan))
        else:
            rows.append((a, b, n, float(np.median(dsig[m])), 100.0 * float((dsig[m] > cs.DSIG).mean())))
    return rows


def fmt_rows(name, rows, unit):
    L = [f"  {name}: bin [{unit}], cells, median dsigma, % > {cs.DSIG}"]
    for a, b, n, med, sh in rows:
        L.append(f"    {a:7.1f} .. {b:7.1f}  {n:6d}  " + ("  (too few)" if np.isnan(med) else f"{med:5.2f}  {sh:5.1f} %"))
    return L


def main():
    if "--aug" in sys.argv[1:]:
        august()
    cs.BOX = None
    D = cs.load(levels=[0, -1])
    deep = D["h"] > cs.SHELF
    D["out"] |= deep
    with np.errstate(divide="ignore", invalid="ignore"):
        shv = np.log10(D["h"] / D["U3"])
    slope, trough, cell_km = bathymetry(D)
    h = D["h"]
    shelf = ~D["out"] & np.isfinite(shv) & np.isfinite(slope)
    plain = shelf & (slope < FLAT) & (h >= PLAIN_H[0]) & (h <= PLAIN_H[1])
    ds = {}
    for p, span in PERIODS.items():
        a = cs.period_mean(D["sig"], span)
        ds[p] = np.where(shelf, a[0] - a[-1], np.nan)

    L = [f"Shelf bathymetry vs stratification, {LABEL} ({' + '.join(r.name for r in cs.RUNS)}: "
         f"{D['T'].shape[0]} daily means), bottom - surface sigma "
         f"(UNESCO 1981, p = 0). Shelf cells: {shelf.sum()} (h <= {cs.SHELF:.0f} m, dry <= 10 %).",
         f"Model bathymetry h (smoothed grid), cell ~{cell_km:.2f} km. Slope |grad h| [m/km]; trough index = "
         f"h - Gaussian(sigma {SMOOTH_KM} km) mean h over water [m], > 0 trough, < 0 bank.",
         f"Plain: slope < {FLAT} m/km and {PLAIN_H[0]:.0f} <= h <= {PLAIN_H[1]:.0f} m: {plain.sum()} cells "
         f"({100 * plain.sum() / shelf.sum():.0f} % of the shelf).",
         f"Slope on the shelf: quartiles {np.nanpercentile(slope[shelf], [25, 50, 75]).round(2)} m/km; "
         f"trough index quartiles {np.nanpercentile(trough[shelf], [25, 50, 75]).round(1)} m.", ""]

    edges = {"h": (h, [0, 25, 50, 75, 100, 125, 150, 175, 200.01], "m"),
             "slope": (slope, [0, 0.5, 1, 2, 4, 8, 16, 1e9], "m/km"),
             "trough index": (trough, [-1e9, -40, -20, -10, -5, 0, 5, 10, 20, 40, 1e9], "m")}
    for p in PERIODS:
        L.append(f"== {p} ==")
        for name, (x, e, unit) in edges.items():
            L += fmt_rows(name, binned(x, ds[p], shelf, e), unit)
        L.append(f"  plain vs not, all shelf and by Simpson-Hunter class: cells, median dsigma, % > {cs.DSIG}")
        classes = [(-np.inf, np.inf, "all")] + SH_CLASSES
        for lo, hi, cname in classes:
            c = shelf & (shv >= lo) & (shv < hi)
            parts = []
            for lab, m in (("plain", c & plain), ("not plain", c & ~plain),
                           ("bank (idx<-5)", c & (trough < -5)), ("trough (idx>5)", c & (trough > 5))):
                v = ds[p][m]
                v = v[np.isfinite(v)]
                parts.append(f"{lab} {v.size} {np.median(v):.2f} {100 * (v > cs.DSIG).mean():.0f} %"
                             if v.size >= 30 else f"{lab} {v.size} -")
            L.append(f"    {cname:9s}: " + " | ".join(parts))
        L.append(f"  depth held fixed: % > {cs.DSIG} (cells) per 25 m depth bin, by bottom form and by SH class")
        L.append("    h bin       | bank idx<-5 | -5..5     | trough >5 | plain     | SH<2.7    | 2.7-3.2   | SH>=3.2")
        for a in range(0, 200, 25):
            hb = shelf & (h >= a) & (h < a + 25.01)
            cols = []
            for m in (hb & (trough < -5), hb & (trough >= -5) & (trough <= 5), hb & (trough > 5), hb & plain,
                      *(hb & (shv >= lo) & (shv < hi) for lo, hi, _ in SH_CLASSES)):
                v = ds[p][m]
                v = v[np.isfinite(v)]
                cols.append(f"{100 * (v > cs.DSIG).mean():3.0f} % {v.size:5d}" if v.size >= 30 else f"  - {v.size:6d}")
            L.append(f"    {a:3d}-{a + 25:3d} m  | " + " | ".join(cols))
        L.append("")
    L += initial_by_depth(h, ~D["land"] & (h > 0) & (h <= cs.SHELF))
    text = "\n".join(L)
    (OUT / f"{NAME}.txt").write_text(text + "\n")
    print(text)

    # maps: month dsigma with depth contours and plain outline; trough index with dsigma = 0.5 contour
    fig, axs = plt.subplots(1, 3, figsize=(20, 8), constrained_layout=True)
    lon, lat = D["lon"], D["lat"]
    hw = np.where(D["land"], np.nan, h)
    for ax, title, field, cmap, vmin, vmax, cb in (
        (axs[0], f"σ bottom − surface, month ({LABEL}) [kg/m³]", ds["month"], "viridis", 0, 3, "kg/m³"),
        (axs[1], f"trough index: h − {SMOOTH_KM:g} km Gaussian mean [m] (blue bank, red trough)",
         np.where(shelf, trough, np.nan), "RdBu_r", -40, 40, "m"),
        (axs[2], "slope |∇h| [m/km] (log)", np.where(shelf, np.log10(np.maximum(slope, 0.01)), np.nan),
         "magma", -1, 1.5, "log10 m/km")):
        pc = ax.pcolormesh(lon, lat, field, cmap=cmap, vmin=vmin, vmax=vmax, shading="auto")
        ax.contour(lon, lat, hw, [50, 100, 150, 200], colors="k", linewidths=0.4)
        ax.contour(lon, lat, plain.astype(float), [0.5], colors="w", linewidths=1.0)
        if field is not ds["month"]:
            ax.contour(lon, lat, ds["month"], [cs.DSIG], colors="lime", linewidths=0.9)
        else:
            ax.contour(lon, lat, np.where(D["out"], np.nan, shv), [cs.SH_CRIT], colors="r", linewidths=1.0)
        cs.map_axes(ax, title, D)
        fig.colorbar(pc, ax=ax, shrink=0.7, label=cb)
    fig.suptitle(f"{LABEL} shelf (h ≤ 200 m). Black: 50/100/150/200 m. White: plain (slope < "
                 f"{FLAT:g} m/km, {PLAIN_H[0]:.0f}–{PLAIN_H[1]:.0f} m). Red (left): log10(h/U³) = 2.7. "
                 f"Green (middle, right): month σ difference = {cs.DSIG}.")
    fig.savefig(OUT / f"{NAME}_maps.png", dpi=85)
    plt.close(fig)

    # bins figure: share stratified vs trough index and vs h, per SH class (month)
    fig, axs = plt.subplots(1, 3, figsize=(17, 4.5), constrained_layout=True)
    for ax, (name, (x, e, unit)) in zip(axs, edges.items()):
        for lo, hi, cname in SH_CLASSES:
            c = shelf & (shv >= lo) & (shv < hi)
            rows = binned(x, ds["month"], c, e)
            xs = np.arange(len(rows))
            ax.plot(xs, [r[4] for r in rows], "o-", label=cname)
        ax.set_xticks(np.arange(len(e) - 1))
        ax.set_xticklabels([f"{a:g}–{b:g}" if abs(b) < 1e8 and abs(a) < 1e8 else (f">{a:g}" if abs(b) >= 1e8 else f"<{b:g}")
                            for a, b in zip(e[:-1], e[1:])], rotation=45, fontsize=7)
        ax.set_xlabel(f"{name} [{unit}]")
        ax.set_ylabel(f"% of cells with σ difference > {cs.DSIG}")
        ax.set_ylim(0, 100)
        ax.grid(alpha=0.3)
        ax.legend(fontsize=8, title="log10(h/U³)")
    fig.suptitle(f"{LABEL} shelf, month mean: share stratified by bottom form, within Simpson–Hunter classes "
                 "(points with < 30 cells left out)")
    fig.savefig(OUT / f"{NAME}_bins.png", dpi=90)
    plt.close(fig)


if __name__ == "__main__":
    main()
