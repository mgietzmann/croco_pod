"""Where does tidal mixing to the bottom stop in Cook Inlet? April 2022, 04c + 04d. Plan: ../NOTES.md,
"Analysis: where does tidal mixing to the bottom stop?".

1. Maps of surface - bottom S, T and sigma (UNESCO 1981 at p = 0) from the daily averages: month mean
   (Apr 1-29), springs (Apr 17-20), neaps (Apr 9-12).
2. Simpson-Hunter log10(h / U^3), U^3 = (3 pi / 4) <|ubar|^3> from the hourly depth-mean current over the
   month; the 2.7 contour on the sigma maps.
3. Sections of S and T vs depth along the deep channel and across the inlet at 60.75N, 60.0N, 59.6N.

Cells dry in more than 10 % of the hours (hourly surface file) are left out: on the flats a daily mean
mixes wet and dry hours.

With --whole: the maps (1, 2) for the whole model grid instead of Cook Inlet, plus the share of the
area that is stratified on each side of the 2.7 contour -> gulf_strat_maps.png, gulf_stratification.txt.

Usage: python cook_stratification.py [--whole] -> files in this folder
"""

import sys

from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import netCDF4
import numpy as np

HERE = Path(__file__).resolve().parent
RIV = HERE.parent / "04_rivers"
RUNS = [RIV / "04c_20days", RIV / "04d_apr21-30"]
GRID = RIV / "sources_2022-04/croco_grd_rivers.nc"
BOX = (-154.3, -149.2, 58.9, 61.6)
DAY0 = np.datetime64("2022-04-01")
SPRINGS = (16, 20)  # daily-average records [start, end): Apr 17-20
NEAPS = (8, 12)  # Apr 9-12
DSIG = 0.5  # [kg/m3] "stratified" threshold along the channel
SH_CRIT = 2.7
SHELF = 200.0  # [m] --whole: only cells this deep or shallower
RUN_TMAX = {}  # optional {run folder: scrum_time [s]}: keep only records before it (runs that overlap)
CHANNEL = [(61.22, -150.05), (61.05, -150.6), (60.75, -151.5), (60.4, -151.75), (60.0, -152.0),
           (59.6, -152.2), (59.25, -152.1), (59.05, -151.98)]  # Anchorage -> Kennedy Entrance
ACROSS = {"60.75N (Forelands)": 60.75, "60.0N": 60.0, "59.6N": 59.6}


def rho_unesco(t, s):
    """UNESCO 1981 density at p = 0 [kg/m3] (as sims/gulf/04_rivers/coastal_current.py)."""
    rw = (999.842594 + 6.793952e-2 * t - 9.095290e-3 * t**2 + 1.001685e-4 * t**3
          - 1.120083e-6 * t**4 + 6.536332e-9 * t**5)  # fmt: skip
    a = 8.24493e-1 - 4.0899e-3 * t + 7.6438e-5 * t**2 - 8.2467e-7 * t**3 + 5.3875e-9 * t**4
    b = -5.72466e-3 + 1.0227e-4 * t - 1.6546e-6 * t**2
    return rw + a * s + b * np.abs(s) ** 1.5 + 4.8314e-4 * s**2


def clean(a):
    a = np.asarray(a, dtype=np.float32)
    return np.where(np.abs(a) > 900, np.nan, a)


# --- data ------------------------------------------------------------------


def box_indices(lat, lon):
    if BOX is None:  # whole grid, less the outer ring (faces on both sides of each cell needed)
        return 1, lat.shape[0] - 1, 1, lat.shape[1] - 1
    inbox = (lon >= BOX[0]) & (lon <= BOX[1]) & (lat >= BOX[2]) & (lat <= BOX[3])
    jj, ii = np.where(inbox)
    return jj.min(), jj.max() + 1, max(ii.min(), 1), ii.max() + 1


def load(levels=slice(None)):
    with netCDF4.Dataset(GRID) as g:
        g.set_auto_mask(False)
        lat, lon, h, mask = g["lat_rho"][:], g["lon_rho"][:], g["h"][:], g["mask_rho"][:] > 0
    j0, j1, i0, i1 = box_indices(lat, lon)
    sl = (slice(j0, j1), slice(i0, i1))
    T, S, Z, dry, u3 = [], [], [], [], []
    def keep(d):
        t = np.asarray(d["scrum_time"][:])
        return slice(None) if run not in RUN_TMAX else slice(0, int((t < RUN_TMAX[run]).sum()))

    for run in RUNS:
        with netCDF4.Dataset(run / "croco_avg.nc") as d:
            d.set_auto_mask(False)
            k = keep(d)
            T.append(clean(d["temp"][k, levels, j0:j1, i0:i1]))
            S.append(clean(d["salt"][k, levels, j0:j1, i0:i1]))
            Z.append(clean(d["zeta"][k, j0:j1, i0:i1]))
            hc, cs_r = float(d["hc"][:]), np.asarray(d["Cs_rho"][:], dtype=float)
        with netCDF4.Dataset(run / "croco_surf.nc") as d:
            d.set_auto_mask(False)
            dry.append(np.abs(d["salt"][keep(d), j0:j1, i0:i1]) > 900)
        with netCDF4.Dataset(run / "croco_his.nc") as d:
            d.set_auto_mask(False)
            k = keep(d)
            ub = clean(d["ubar"][k, j0:j1, i0 - 1 : i1])
            vb = clean(d["vbar"][k, j0 - 1 : j1, i0:i1])
        with np.errstate(invalid="ignore"):
            ur = np.nanmean(np.stack([ub[:, :, 1:], ub[:, :, :-1]]), axis=0)
            vr = np.nanmean(np.stack([vb[:, 1:, :], vb[:, :-1, :]]), axis=0)
        u3.append(np.hypot(ur, vr) ** 3)
    D = dict(lat=lat[sl], lon=lon[sl], h=h[sl], land=~mask[sl], hc=hc, cs_r=cs_r)
    D["T"], D["S"], D["zeta"] = np.concatenate(T), np.concatenate(S), np.concatenate(Z)
    D["frac_dry"] = np.concatenate(dry).mean(axis=0)
    with np.errstate(invalid="ignore"):
        D["U3"] = (3 * np.pi / 4) * np.nanmean(np.concatenate(u3), axis=0)
    D["out"] = D["land"] | (D["frac_dry"] > 0.1)
    for k in ("T", "S"):
        D[k][:, :, D["out"]] = np.nan
    D["sig"] = rho_unesco(D["T"], D["S"]) - 1000
    return D


def z_rho(D, zeta, h):
    """Depths of the s-levels [m] (NEW_S_COORD), shape (N, ...)."""
    n = len(D["cs_r"])
    sc = (np.arange(n) - n + 0.5) / n
    shp = (n,) + (1,) * np.ndim(h)
    z0 = (D["hc"] * sc.reshape(shp) + h * D["cs_r"].reshape(shp)) / (D["hc"] + h)
    return zeta + (zeta + h) * z0


def period_mean(a, span):
    return np.nanmean(a[slice(*span)], axis=0)


def channel_path(D):
    """Nearest wet cells along the CHANNEL waypoints, ~1 km apart, duplicates dropped."""
    pts, cells = [], []
    for (la0, lo0), (la1, lo1) in zip(CHANNEL[:-1], CHANNEL[1:]):
        km = np.hypot((la1 - la0) * 111, (lo1 - lo0) * 111 * np.cos(np.radians(60)))
        for f in np.linspace(0, 1, max(int(km), 2), endpoint=False):
            pts.append((la0 + f * (la1 - la0), lo0 + f * (lo1 - lo0)))
    pts.append(CHANNEL[-1])
    cost = np.where(D["out"], np.inf, 0.0)
    for la, lo in pts:
        dd = (D["lat"] - la) ** 2 + ((D["lon"] - lo) * np.cos(np.radians(la))) ** 2 + cost
        c = np.unravel_index(np.argmin(dd), dd.shape)
        if not cells or c != cells[-1]:
            cells.append(c)
    jj, ii = np.array(cells).T
    step = np.hypot(np.diff(D["lat"][jj, ii]) * 111.2,
                    np.diff(D["lon"][jj, ii]) * 111.2 * np.cos(np.radians(D["lat"][jj, ii][1:])))
    return jj, ii, np.concatenate([[0], np.cumsum(step)])


def across_path(D, lat0):
    j = int(np.argmin(np.abs(D["lat"][:, D["lat"].shape[1] // 2] - lat0)))
    ii = np.where(~D["out"][j] & (D["lon"][j] < -150.9))[0]
    # the widest contiguous run of wet cells (the inlet, not a side bay)
    runs = np.split(ii, np.where(np.diff(ii) > 1)[0] + 1)
    ii = max(runs, key=len)
    return np.full(len(ii), j), ii, D["lon"][j, ii]


# --- figures ---------------------------------------------------------------


def map_axes(ax, title, D):
    ax.set_facecolor("0.8")
    box = BOX or (D["lon"].min(), D["lon"].max(), D["lat"].min(), D["lat"].max())
    ax.set_xlim(box[0], box[1])
    ax.set_ylim(box[2], box[3])
    ax.set_aspect(1 / np.cos(np.radians(0.5 * (box[2] + box[3]))))
    ax.set_title(title, fontsize=9)


def fig_maps(D, sh, path, name="cook", figsize=(15, 14)):
    periods = {"month Apr 1-29": (0, None), "neaps Apr 9-12": NEAPS, "springs Apr 17-20": SPRINGS}
    rows = [("sig", "σ bottom − surface [kg/m³]", 0, 3, "viridis"),
            ("S", "S bottom − surface", 0, 4, "viridis"), ("T", "T surface − bottom [°C]", -1, 1, "RdBu_r")]
    fig, axs = plt.subplots(3, 3, figsize=figsize, constrained_layout=True)
    for r, (var, label, vmin, vmax, cmap) in enumerate(rows):
        for c, (pname, span) in enumerate(periods.items()):
            a = period_mean(D[var], span)
            d = a[-1] - a[0] if var == "T" else a[0] - a[-1]  # level 0 = bottom, -1 = surface
            ax = axs[r, c]
            pc = ax.pcolormesh(D["lon"], D["lat"], d, cmap=cmap, vmin=vmin, vmax=vmax, shading="auto")
            if var == "sig":
                ax.contour(D["lon"], D["lat"], np.where(D["out"], np.nan, sh), [SH_CRIT], colors="r",
                           linewidths=1.2)
                if path is not None:
                    ax.plot(D["lon"][path[0], path[1]], D["lat"][path[0], path[1]], "w-", lw=0.8)
            map_axes(ax, f"{label}, {pname}", D)
        fig.colorbar(pc, ax=axs[r], shrink=0.8)
    where = "Cook Inlet" if name == "cook" else f"Whole grid, shelf (h <= {SHELF:.0f} m),"
    fig.suptitle(f"{where} stratification, April 2022 (daily means).\nRed: log10(h/U³) = 2.7 "
                 "(Simpson–Hunter; mixed on the low side). "
                 + ("White: channel section. Grey: land or dry > 10 %." if path is not None
                    else f"Grey: land, dry > 10 %, or deeper than {SHELF:.0f} m."))
    fig.savefig(HERE / f"{name}_strat_maps.png", dpi=90)
    plt.close(fig)


def section(D, jj, ii, span):
    T, S = period_mean(D["T"], span)[:, jj, ii], period_mean(D["S"], span)[:, jj, ii]
    zeta = period_mean(D["zeta"], span)[jj, ii]
    return T, S, z_rho(D, zeta, D["h"][jj, ii])


def fig_sections(D, path, xlab):
    sections = {"channel, Anchorage → Kennedy Entrance": (path, "distance [km]")}
    for name, lat0 in ACROSS.items():
        jj, ii, x = across_path(D, lat0)
        sections[f"across {name}"] = ((jj, ii, x), "longitude")
    periods = {"neaps Apr 9-12": NEAPS, "springs Apr 17-20": SPRINGS}
    fig, axs = plt.subplots(len(sections), 4, figsize=(20, 4.2 * len(sections)), constrained_layout=True)
    for r, (name, ((jj, ii, x), xl)) in enumerate(sections.items()):
        c = 0
        for pname, span in periods.items():
            T, S, z = section(D, jj, ii, span)
            X = np.broadcast_to(x, z.shape)
            for var, a, vmin, vmax, cmap in (("S", S, 24, 32.5, "viridis"), ("T", T, 1, 6, "plasma")):
                ax = axs[r, c]
                pc = ax.pcolormesh(X, z, a, cmap=cmap, vmin=vmin, vmax=vmax, shading="gouraud")
                ax.contour(X, z, a, levels=np.arange(vmin, vmax + 0.01, 0.5 if var == "S" else 0.25),
                           colors="k", linewidths=0.3)
                ax.fill_between(x, -D["h"][jj, ii], -300, color="0.5")
                ax.set_ylim(-max(50, float(np.nanmax(D["h"][jj, ii])) + 5), 2)
                ax.set_title(f"{var}, {name}, {pname}", fontsize=8)
                ax.set_xlabel(xl)
                ax.set_ylabel("z [m]")
                fig.colorbar(pc, ax=ax, shrink=0.8)
                c += 1
    fig.savefig(HERE / "cook_strat_sections.png", dpi=85)
    plt.close(fig)


# --- numbers ---------------------------------------------------------------


def channel_numbers(D, sh, path):
    jj, ii, dist = path
    L = ["Along the channel (Anchorage -> Kennedy Entrance), seaward:"]
    shp = sh[jj, ii]
    cross = np.where(shp > SH_CRIT)[0]
    first_sh = cross[0] if cross.size else None
    if first_sh is not None:
        L.append(f"  log10(h/U^3) first > {SH_CRIT} at {dist[first_sh]:.0f} km "
                 f"({D['lat'][jj[first_sh], ii[first_sh]]:.2f}N {-D['lon'][jj[first_sh], ii[first_sh]]:.2f}W, "
                 f"h {D['h'][jj[first_sh], ii[first_sh]]:.0f} m)")
    for pname, span in (("month", (0, None)), ("neaps", NEAPS), ("springs", SPRINGS)):
        a = period_mean(D["sig"], span)
        ds = (a[0] - a[-1])[jj, ii]
        hit = np.where(ds > DSIG)[0]
        if hit.size:
            k = hit[0]
            L.append(f"  {pname:7s}: bottom - surface sigma first > {DSIG} at {dist[k]:.0f} km "
                     f"({D['lat'][jj[k], ii[k]]:.2f}N {-D['lon'][jj[k], ii[k]]:.2f}W, h {D['h'][jj[k], ii[k]]:.0f} m); "
                     f"max {np.nanmax(ds):.2f} at {dist[np.nanargmax(ds)]:.0f} km")
        else:
            L.append(f"  {pname:7s}: never > {DSIG}; max {np.nanmax(ds):.2f}")
    L.append("  every 20 km: dist, h, log10(h/U^3), dsigma month / neaps / springs, dS month, dT month")
    a_m, a_n, a_s = (period_mean(D["sig"], s) for s in ((0, None), NEAPS, SPRINGS))
    Sm, Tm = period_mean(D["S"], (0, None)), period_mean(D["T"], (0, None))
    nxt = 0
    for k in range(len(dist)):
        if dist[k] >= nxt:
            j, i = jj[k], ii[k]
            L.append(f"    {dist[k]:4.0f} km {D['h'][j, i]:5.0f} m  {shp[k]:4.2f}  "
                     f"{a_m[0, j, i] - a_m[-1, j, i]:5.2f} / {a_n[0, j, i] - a_n[-1, j, i]:5.2f} / "
                     f"{a_s[0, j, i] - a_s[-1, j, i]:5.2f}   {Sm[0, j, i] - Sm[-1, j, i]:5.2f}  "
                     f"{Tm[-1, j, i] - Tm[0, j, i]:+5.2f}")
            nxt += 20
    return L


def area_numbers(D, sh):
    """Share of the wet area stratified (sigma difference > DSIG), overall and on each side of SH_CRIT."""
    wet = ~D["out"] & np.isfinite(sh)
    mixed_side, strat_side = wet & (sh < SH_CRIT), wet & (sh >= SH_CRIT)
    L = [f"Wet cells (dry <= 10 % of hours): {wet.sum()}; log10(h/U^3) < {SH_CRIT}: "
         f"{mixed_side.sum()} ({100 * mixed_side.sum() / wet.sum():.0f} %), >= {SH_CRIT}: {strat_side.sum()}",
         f"Share of cells with bottom - surface sigma > {DSIG} kg/m3:"]
    for pname, span in (("month", (0, None)), ("neaps", NEAPS), ("springs", SPRINGS)):
        a = period_mean(D["sig"], span)
        st = (a[0] - a[-1]) > DSIG
        L.append(f"  {pname:7s}: all {100 * (st & wet).sum() / wet.sum():4.1f} %, "
                 f"where log10(h/U^3) < {SH_CRIT}: {100 * (st & mixed_side).sum() / mixed_side.sum():4.1f} %, "
                 f">= {SH_CRIT}: {100 * (st & strat_side).sum() / strat_side.sum():4.1f} %")
    return L


def main_whole():
    global BOX
    BOX = None
    D = load(levels=[0, -1])  # bottom and surface only
    # off the shelf "surface - bottom" compares the surface with the deep ocean: not about tidal mixing
    deep = D["h"] > SHELF
    D["out"] |= deep
    for k in ("T", "S", "sig"):
        D[k][:, :, deep] = np.nan
    with np.errstate(divide="ignore", invalid="ignore"):
        sh = np.log10(D["h"] / D["U3"])
    L = [f"Whole-grid stratification, April 2022: {D['T'].shape[0]} daily means, sigma = UNESCO 1981 at "
         f"p = 0, bottom - surface; shelf only (h <= {SHELF:.0f} m); cells dry > 10 % of hours left out", ""]
    L += area_numbers(D, sh)
    text = "\n".join(L)
    (HERE / "gulf_stratification.txt").write_text(text + "\n")
    print(text)
    fig_maps(D, sh, None, name="gulf", figsize=(15, 16))


def main():
    if "--whole" in sys.argv[1:]:
        return main_whole()
    D = load()
    with np.errstate(divide="ignore", invalid="ignore"):
        sh = np.log10(D["h"] / D["U3"])
    path = channel_path(D)
    L = [f"Cook Inlet stratification, April 2022: {D['T'].shape[0]} daily means (Apr 1-{D['T'].shape[0]}), "
         "sigma = UNESCO 1981 at p = 0, bottom - surface; cells dry > 10 % of hours left out", ""]
    L += channel_numbers(D, sh, path)
    text = "\n".join(L)
    (HERE / "cook_stratification.txt").write_text(text + "\n")
    print(text)
    fig_maps(D, sh, path)
    fig_sections(D, path, "distance [km]")


if __name__ == "__main__":
    main()
