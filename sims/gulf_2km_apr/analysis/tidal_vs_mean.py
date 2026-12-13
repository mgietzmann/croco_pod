"""How do the month-mean bottom currents (bottom_currents.py) compare with the tidal currents? April 2022.

Tidal current: the hourly depth-mean current (ubar, vbar of croco_his.nc; no hourly 3D velocity was saved)
minus its 25-hour running mean (per run; the first and last 12 h of each run dropped). Amplitude
A = sqrt(2 (var u' + var v')): for one constituent this is sqrt(major^2 + minor^2) of its ellipse, for a
rectilinear tide the peak speed. It also holds whatever else varies within a day (inertial, wind gusts).
Near the bed friction makes the tidal current smaller than its depth mean, so A is an upper bound for the
bottom 25 m and the ratio mean / A a lower bound.

Usage: python tidal_vs_mean.py -> tidal_vs_mean.png, tidal_vs_mean.txt
"""

from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.colors as mcolors
import matplotlib.pyplot as plt
import netCDF4
import numpy as np

import bottom_currents as bc
import cook_stratification as cs

HERE = Path(__file__).resolve().parent
WIN = 25  # hours


def running_dev(a):
    """a - centred WIN-hour running mean, edges dropped. a: (t, y, x) with NaN -> 0 handled by caller."""
    c = np.cumsum(np.concatenate([np.zeros((1,) + a.shape[1:], a.dtype), a], axis=0), axis=0, dtype=np.float64)
    m = (c[WIN:] - c[:-WIN]) / WIN  # mean of a[k : k + WIN]
    return a[WIN // 2 : WIN // 2 + m.shape[0]] - m


def tidal_amplitude(h):
    S, N = 0.0, 0
    for run in cs.RUNS:
        with netCDF4.Dataset(run / "croco_his.nc") as d:
            d.set_auto_mask(False)
            ub = np.nan_to_num(cs.clean(d["ubar"][:]))
            vb = np.nan_to_num(cs.clean(d["vbar"][:]))
        ur = np.zeros((ub.shape[0],) + h.shape, np.float32)
        vr = np.zeros_like(ur)
        ur[:, :, 1:-1] = 0.5 * (ub[:, :, 1:] + ub[:, :, :-1])
        vr[:, 1:-1, :] = 0.5 * (vb[:, 1:, :] + vb[:, :-1, :])
        du, dv = running_dev(ur), running_dev(vr)
        S = S + (du**2 + dv**2).sum(axis=0)
        N += du.shape[0]
    return np.sqrt(2 * S / N), N


def main():
    R = bc.compute()
    lat, lon, h, mask, out, spd = (R[k] for k in ("lat", "lon", "h", "mask", "out", "spd"))
    A, nh = tidal_amplitude(h)
    A = np.where(out, np.nan, A)
    with np.errstate(invalid="ignore", divide="ignore"):
        ratio = spd / A
    ok = np.isfinite(ratio) & (A > 0)
    shelf = ok & (h <= 200)
    deep = ok & (h > 200)
    bx = (-154.3, -149.2, 58.9, 61.6)  # as cook_stratification.BOX
    cook = ok & (lon >= bx[0]) & (lon <= bx[1]) & (lat >= bx[2]) & (lat <= bx[3])

    def stats(m, name):
        r = ratio[m]
        return (f"  {name:28s} cells {m.sum():6d} | tide A median {np.median(A[m]) * 100:5.1f} cm/s "
                f"(5-95 % {np.percentile(A[m], 5) * 100:4.1f}-{np.percentile(A[m], 95) * 100:5.1f}) | "
                f"mean bottom {np.median(spd[m]) * 100:4.1f} cm/s | ratio median {np.median(r):.2f}, "
                f"> 0.5: {100 * (r > 0.5).mean():3.0f} %, > 1: {100 * (r > 1).mean():3.0f} %")

    L = [f"Month-mean bottom-{bc.BOTTOM:g} m current vs tidal amplitude, April 2022 ({R['n']} daily means; "
         f"tide from {nh} hourly depth-mean records)",
         "A = sqrt(2 (var u' + var v')) of ubar, vbar minus their 25 h running mean (depth mean: an upper bound "
         "for the bottom 25 m)", "",
         stats(ok, "all wet"), stats(shelf, "shelf (h <= 200 m)"), stats(deep, "off shelf (h > 200 m)"),
         stats(cook, "Cook Inlet box")]
    for a, b in ((0, 50), (50, 100), (100, 200)):
        L.append(stats(shelf & (h > a) & (h <= b) if a else shelf & (h <= b), f"shelf {a}-{b} m"))
    text = "\n".join(L)
    (HERE / "tidal_vs_mean.txt").write_text(text + "\n")
    print(text)

    fig, axs = plt.subplots(1, 3, figsize=(21, 8), constrained_layout=True)
    hw = np.where(mask, h, np.nan)
    panels = ((axs[0], A * 100, "tidal amplitude A, depth mean [cm/s] (log)", "viridis", mcolors.LogNorm(1, 300)),
              (axs[1], spd * 100, f"month-mean current, bottom {bc.BOTTOM:g} m [cm/s] (log)", "viridis",
               mcolors.LogNorm(1, 300)),
              (axs[2], ratio, "ratio mean bottom / tidal amplitude (log)", "RdBu_r", mcolors.LogNorm(0.01, 100)))
    for ax, f, title, cmap, norm in panels:
        pc = ax.pcolormesh(lon, lat, f, cmap=cmap, norm=norm, shading="auto")
        ax.contour(lon, lat, hw, [50, 200], colors="0.3", linewidths=0.5)
        ax.set_facecolor("0.8")
        ax.set_xlim(lon.min(), lon.max())
        ax.set_ylim(lat.min(), lat.max())
        ax.set_aspect(1 / np.cos(np.radians(lat.mean())))
        ax.set_title(title, fontsize=10)
        fig.colorbar(pc, ax=ax, shrink=0.7)
    fig.suptitle("April 2022: mean bottom current vs tide. Ratio < 1 (blue): tide dominates; > 1 (red): the mean "
                 "flow is bigger than the tide. Grey: 50 and 200 m.", fontsize=11)
    fig.savefig(HERE / "tidal_vs_mean.png", dpi=90)
    plt.close(fig)


if __name__ == "__main__":
    main()
