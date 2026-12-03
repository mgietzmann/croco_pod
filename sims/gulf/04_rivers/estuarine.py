"""Is there an estuarine circulation in Cook Inlet? Tide-averaged flow and salt across sections.

From daily averages over a span of days (default 11-30), at three cross-inlet sections (model rows,
flow through the v-faces north of the row, + = up-inlet): the mean velocity and salinity across each
section, and the salt carried by the mean flow split into
- net: section-mean velocity x section-mean salinity (the river outflow pushing the section seaward),
- vertical exchange: surface vs bottom in each column (gravitational circulation),
- lateral exchange: column means across the section (one shore out, the other in),
as salt fluxes [PSU m3/s] and as freshwater equivalents (- flux / 33) [m3/s]. Only the mean flow:
what the tide carries back and forth is not in it. Daily means hold a tidal residual each day; over
many days it partly averages out.

WARNING: the "net" line is the Eulerian mean flow (from daily-mean velocity and layer thickness). In a
strongly tidal estuary it misses the Stokes transport (more water moves up-inlet on the deep flood) and so
shows the seaward return current, not the river outflow (04a Forelands: -59,000 m3/s vs ~4,400 of rivers).
Use the exchange terms (vertical, lateral) and the profiles; for net export use box budgets (cook_exchange.py).

Usage: python estuarine.py RUN_DIR SOURCES_DIR [FIRST_DAY LAST_DAY]
Writes estuarine.png and estuarine.txt into RUN_DIR.
"""

import sys
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import xarray as xr

SECTIONS = {"Forelands": (188, 63, 68), "mid inlet (Kalgin)": (173, 47, 66), "lower inlet": (155, 35, 69)}
S0 = 33.0


def clean(a):
    a = np.asarray(a, float)
    a[np.abs(a) > 900] = np.nan
    return a


def main() -> None:
    run, src = Path(sys.argv[1]), Path(sys.argv[2])
    d0, d1 = (int(sys.argv[3]), int(sys.argv[4])) if len(sys.argv) > 4 else (11, 30)
    grd = xr.open_dataset(src / "croco_grd_rivers.nc")
    lon, h = grd.lon_rho.values, grd.h.values
    dx = 1.0 / grd.pm.values
    avg = xr.open_dataset(run / "croco_avg.nc", decode_times=False)
    days = range(d0 - 1, min(d1, avg.sizes["time"]))
    hc, cs = float(avg.hc), avg.Cs_w.values
    n = len(cs) - 1
    sw = (np.arange(n + 1) - n) / n
    lines = [f"estuarine circulation, {run}, mean of days {d0}-{min(d1, avg.sizes['time'])}; + = up-inlet (north)"]
    fig, axs = plt.subplots(2, len(SECTIONS), figsize=(6 * len(SECTIONS), 9), constrained_layout=True)
    for col, (name, (j, i0, i1)) in enumerate(SECTIONS.items()):
        ii = np.arange(i0, i1 + 1)
        v_acc = s_acc = hz_acc = 0.0
        for k in days:
            zeta = clean(avg.zeta[k])
            hf = 0.5 * (h[j, ii] + h[j + 1, ii])
            zf = np.nan_to_num(0.5 * (zeta[j, ii] + zeta[j + 1, ii]), nan=-1.0)
            zf = np.maximum(zf, -hf)  # dry face: zero thickness
            zw = np.array([zf + (zf + hf) * (hc * a + hf * c) / (hc + hf) for a, c in zip(sw, cs)])
            hz = np.diff(zw, axis=0)
            v = np.nan_to_num(clean(avg.v[k, :, j, ii]))
            s = 0.5 * (clean(avg.salt[k, :, j, ii]) + clean(avg.salt[k, :, j + 1, ii]))
            v_acc = v_acc + v * hz
            s_acc = s_acc + np.nan_to_num(s) * hz
            hz_acc = hz_acc + hz
        hz_m = hz_acc / len(days)
        safe = np.where(hz_acc > 0, hz_acc, np.nan)
        v_m = np.nan_to_num(v_acc / safe)  # thickness-weighted mean velocity
        s_m = s_acc / safe
        w = 0.5 * (dx[j, ii] + dx[j + 1, ii])
        da = hz_m * w  # (z, x) face areas
        area = da.sum()
        q = (v_m * da).sum()
        v0, s0 = q / area, np.nansum(s_m * da) / area
        vp, sp = v_m - v0, s_m - s0
        col_area = da.sum(0)
        vbar = (vp * da).sum(0) / col_area  # column means of the deviations
        sbar = np.nansum(sp * da, axis=0) / np.where(col_area > 0, col_area, np.nan)
        vbar = np.nan_to_num(vbar)
        sbar = np.nan_to_num(sbar)
        sp = np.nan_to_num(sp)
        lateral = (vbar * sbar * col_area).sum()
        vertical = ((vp - vbar) * (sp - sbar) * da).sum()
        total = np.nansum(v_m * s_m * da)
        lines.append(f"{name} (row {j}, {len(ii)} faces, {w.sum() / 1e3:.0f} km, {area / 1e6:.2f} km2): "
                     f"net volume flow {q:+8.0f} m3/s, section-mean S {s0:.2f}")  # fmt: skip
        for label, f in (("net (Q x S)", q * s0), ("vertical exchange", vertical), ("lateral exchange", lateral),
                         ("total mean-flow salt flux", total)):  # fmt: skip
            lines.append(f"   {label:26s} {f:+10.0f} PSU m3/s   = freshwater {-f / S0:+8.0f} m3/s")
        lines.append(f"   surface vs bottom velocity (section mean over the top / bottom 5 levels): "
                     f"{(v_m[-5:] * da[-5:]).sum() / da[-5:].sum():+.3f} / {(v_m[:5] * da[:5]).sum() / da[:5].sum():+.3f} m/s; "
                     f"S top / bottom {(s_m[-5:] * da[-5:]).sum() / da[-5:].sum():.2f} / {(s_m[:5] * da[:5]).sum() / da[:5].sum():.2f}")  # fmt: skip
        x = np.broadcast_to(lon[j, ii], v_m.shape)
        zc = -(np.cumsum(hz_m[::-1], axis=0)[::-1] - 0.5 * hz_m)  # layer-centre depth below the surface
        for row, (f, cmap, lims, lab) in enumerate(((v_m, "RdBu_r", (-0.3, 0.3), "mean v [m/s], + up-inlet"),
                                                     (s_m, "viridis", (20, 32), "mean salinity"))):  # fmt: skip
            ax = axs[row, col]
            pc = ax.pcolormesh(x, zc, f, shading="nearest", cmap=cmap, vmin=lims[0], vmax=lims[1])
            ax.set_title(f"{name}: {lab}", fontsize=10)
            ax.set_xlabel("longitude (west → east)")
            ax.set_ylabel("depth [m]")
            fig.colorbar(pc, ax=ax, shrink=0.8)
    fig.savefig(run / "estuarine.png", dpi=80)
    (run / "estuarine.txt").write_text("\n".join(lines) + "\n")
    print("\n".join(lines))


if __name__ == "__main__":
    main()
