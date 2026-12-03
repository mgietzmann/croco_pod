"""Movie: Cook Inlet surface salinity, two runs side by side and their difference, hourly, with 25 h
mean current directions (unit arrows; black >= 0.05 m/s, grey slower) and each run's river sources
(circles sized by flow).

Usage: python cook_movie.py OUT.mp4 NAME_A=RUN_A:SOURCES_A NAME_B=RUN_B:SOURCES_B
  e.g. python cook_movie.py 04c_forelands/cook_movie.mp4 04a=04a_rivers:sources_2022-08c \
       04c=04c_forelands:sources_2022-08_forelands
The grid (mask) is the second run's sources' grid (merged runs: SOURCES_B/merged if present).
"""

import shutil
import subprocess
import sys
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import xarray as xr

BOX = (-154.3, -149.2, 58.9, 61.6)
WINDOW, STRIDE, SLOW = 25, 2, 0.05


def clean(a):
    a = np.asarray(a, float)
    a[a < -900] = np.nan
    return a


def to_rho(u, v):
    ur = np.full(u.shape[:-1] + (u.shape[-1] + 1,), np.nan)  # (t, ny, nx) from u (t, ny, nx-1)
    vr = np.full(ur.shape, np.nan)  # v is (t, ny-1, nx)
    ur[..., :, 1:-1] = 0.5 * (u[..., :, :-1] + u[..., :, 1:])
    vr[..., 1:-1, :] = 0.5 * (v[..., :-1, :] + v[..., 1:, :])
    return ur, vr


def main() -> None:
    out = Path(sys.argv[1])
    runs = {}
    for arg in sys.argv[2:]:
        name, rest = arg.split("=", 1)
        run, src = rest.split(":")
        runs[name] = (Path(run), Path(src))
    src_b = list(runs.values())[-1][1]
    grid_path = src_b / "merged" / "croco_grd_rivers.nc"
    grd = xr.open_dataset(grid_path if grid_path.exists() else src_b / "croco_grd_rivers.nc")
    lon, lat = grd.lon_rho.values, grd.lat_rho.values
    mask = grd.mask_rho.values > 0.5
    sel = (lon > BOX[0] - 0.3) & (lon < BOX[1] + 0.3) & (lat > BOX[2] - 0.3) & (lat < BOX[3] + 0.3)
    jj, ii = np.where(sel)
    J, I = slice(jj.min(), jj.max() + 1), slice(ii.min(), ii.max() + 1)
    lo, la, m = lon[J, I], lat[J, I], mask[J, I]
    data = {}
    for name, (run, src) in runs.items():
        surf = xr.open_dataset(run / "croco_surf.nc", decode_times=False)
        s = clean(surf.salt.values[:, J, I])
        u, v = to_rho(clean(surf.u.values), clean(surf.v.values))  # full grid, then crop
        u, v = u[:, J, I], v[:, J, I]
        df = pd.read_csv(src / "sources.csv")
        data[name] = (s, u, v, df, surf.scrum_time.values)
    nt = min(d[0].shape[0] for d in data.values())
    half = WINDOW // 2
    frames = out.parent / f"frames_{out.stem}"
    shutil.rmtree(frames, ignore_errors=True)
    frames.mkdir(parents=True)
    cm = plt.get_cmap("viridis").copy()
    cm.set_bad("0.85")
    names = list(data)
    t0 = data[names[0]][4][0]
    for n, k in enumerate(range(half, nt - half)):
        fig, axs = plt.subplots(1, 3, figsize=(19, 7.5), constrained_layout=True)
        for ax, name in zip(axs[:2], names):
            s, u, v, df, _ = data[name]
            ub = np.nanmean(u[k - half : k + half + 1], axis=0)
            vb = np.nanmean(v[k - half : k + half + 1], axis=0)
            pc = ax.pcolormesh(lo, la, np.where(m, s[k], np.nan), cmap=cm, vmin=15, vmax=32, shading="auto")
            sp = np.hypot(ub, vb)
            st = np.s_[::STRIDE, ::STRIDE]
            ok = np.isfinite(sp[st]) & (sp[st] > 1e-3) & m[st]
            x, y = lo[st][ok], la[st][ok]
            du = ub[st][ok] / sp[st][ok] / np.cos(np.deg2rad(y))
            dv = vb[st][ok] / sp[st][ok]
            fast = sp[st][ok] >= SLOW
            for f, col in ((~fast, "0.6"), (fast, "k")):
                ax.quiver(x[f], y[f], du[f], dv[f], color=col, angles="xy", pivot="middle", scale=40,
                          width=0.0025, headwidth=4, headlength=4)  # fmt: skip
            inb = df.coast_lon.between(BOX[0], BOX[1]) & df.coast_lat.between(BOX[2], BOX[3])
            ax.scatter(df.head_lon[inb], df.head_lat[inb], s=10 + df.flow_m3s[inb] / 8, facecolor="none",
                       edgecolor="m", lw=1.2, zorder=5)  # fmt: skip
            ax.set_title(f"{name}: surface salinity, 25 h mean current direction, sources (magenta)")
            fig.colorbar(pc, ax=ax, shrink=0.7)
        d = np.where(m, data[names[1]][0][k] - data[names[0]][0][k], np.nan)
        pc = axs[2].pcolormesh(lo, la, d, cmap="RdBu", vmin=-5, vmax=5, shading="auto")
        axs[2].set_title(f"{names[1]} - {names[0]} (red = {names[1]} fresher)")
        fig.colorbar(pc, ax=axs[2], shrink=0.7)
        for ax in axs:
            ax.contour(lo, la, m, [0.5], colors="k", linewidths=0.4)
            ax.set_xlim(BOX[0], BOX[1])
            ax.set_ylim(BOX[2], BOX[3])
            ax.set_aspect(1 / np.cos(np.deg2rad(60.2)))
        hour = (data[names[0]][4][k] - t0) / 3600
        when = np.datetime64("2022-08-01T00") + np.timedelta64(round(hour), "h")
        fig.suptitle(f"Cook Inlet, {str(when).replace('T', ' ')}:00 UTC")
        fig.savefig(frames / f"f{n:04d}.png", dpi=70)
        plt.close(fig)
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-framerate", "8", "-i", str(frames / "f%04d.png"),
                    "-pix_fmt", "yuv420p", "-vf", "pad=ceil(iw/2)*2:ceil(ih/2)*2", str(out)], check=True)  # fmt: skip
    print(f"wrote {out}")


if __name__ == "__main__":
    main()
