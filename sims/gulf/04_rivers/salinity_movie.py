"""Movie: hourly surface salinity with surface current direction (unit arrows; speed shown by the
arrow colour: grey slower than 0.2 m/s, or 0.05 m/s with --tide-mean, black faster), whole box + Prince William Sound/Copper + Cook Inlet.

With --tide-mean the arrows are 25 h running means centred on each hour (mostly removes the
semidiurnal and diurnal tide, leaving the drift that carries the plumes); salinity stays hourly.

Usage: python salinity_movie.py RUN_DIR SOURCES_DIR [--tide-mean]
  -> RUN_DIR/salinity_movie.mp4 (or salinity_movie_25h.mp4)
"""

import shutil
import subprocess
import sys
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import xarray as xr

VIEWS = [  # title, box, arrow stride (cells)
    ("whole box", None, 6),
    ("Prince William Sound + Copper", (-148.8, -144.0, 59.6, 61.3), 2),
    ("Cook Inlet", (-154.3, -149.2, 58.9, 61.6), 2),
]
SLOW = 0.2  # m/s
WINDOW = 25  # h, running mean for --tide-mean
LABEL = "04a"  # run name in the title (callers may set it)


def clean(a):
    a = np.asarray(a, float)
    a[a < -900] = np.nan
    return a


def main() -> None:
    run, src = Path(sys.argv[1]), Path(sys.argv[2])
    tide_mean = "--tide-mean" in sys.argv[3:]
    name = "salinity_movie_25h" if tide_mean else "salinity_movie"
    slow = 0.05 if tide_mean else SLOW
    grd = xr.open_dataset(src / "croco_grd_rivers.nc")
    lon, lat = grd.lon_rho.values, grd.lat_rho.values
    mask = grd.mask_rho.values > 0.5
    surf = xr.open_dataset(run / "croco_surf.nc", decode_times=False)
    t0 = float(surf.scrum_time[0])
    frames = run / f"frames_{name}"
    shutil.rmtree(frames, ignore_errors=True)
    frames.mkdir()
    cm = plt.get_cmap("viridis").copy()
    cm.set_bad("0.85")
    nt = surf.sizes["time"]
    if tide_mean:
        uall, vall = clean(surf.u.values), clean(surf.v.values)
        half = WINDOW // 2
        frames_k = range(half, nt - half)
    else:
        frames_k = range(nt)
    for n_frame, k in enumerate(frames_k):
        s = np.where(mask, clean(surf.salt[k]), np.nan)
        if tide_mean:
            u = np.nanmean(uall[k - half : k + half + 1], axis=0)
            v = np.nanmean(vall[k - half : k + half + 1], axis=0)
        else:
            u, v = clean(surf.u[k]), clean(surf.v[k])
        ur = np.full(s.shape, np.nan)
        vr = np.full(s.shape, np.nan)
        ur[:, 1:-1] = 0.5 * (u[:, :-1] + u[:, 1:])
        vr[1:-1, :] = 0.5 * (v[:-1, :] + v[1:, :])
        sp = np.hypot(ur, vr)
        fig = plt.figure(figsize=(19, 8.5), constrained_layout=True)
        gs = fig.add_gridspec(1, 3, width_ratios=[1.1, 1, 1])
        for n, (title, box, st) in enumerate(VIEWS):
            ax = fig.add_subplot(gs[0, n])
            pc = ax.pcolormesh(lon, lat, s, shading="auto", cmap=cm, vmin=18, vmax=32.5)
            ax.contour(lon, lat, mask, [0.5], colors="k", linewidths=0.4)
            sl = np.s_[::st, ::st]
            ok = np.isfinite(sp[sl]) & (sp[sl] > 1e-3)
            x, y = lon[sl][ok], lat[sl][ok]
            cx = 1 / np.cos(np.deg2rad(lat[sl][ok]))
            du, dv = (ur[sl][ok] / sp[sl][ok]) * cx, vr[sl][ok] / sp[sl][ok]
            fast = sp[sl][ok] >= slow
            for sel, col in ((~fast, "0.55"), (fast, "k")):
                ax.quiver(x[sel], y[sel], du[sel], dv[sel], color=col, angles="xy", pivot="middle",
                          scale=55 if box is None else 38, width=0.0022, headwidth=4, headlength=4)  # fmt: skip
            if box:
                ax.set_xlim(box[0], box[1])
                ax.set_ylim(box[2], box[3])
            y0, y1 = ax.get_ylim()
            ax.set_aspect(1 / np.cos(np.deg2rad(0.5 * (y0 + y1))))
            ax.set_title(title)
        fig.colorbar(pc, ax=fig.axes, shrink=0.6, label="surface salinity")
        hour = (float(surf.scrum_time[k]) - t0) / 3600
        day = np.datetime64("2022-08-01T00") + np.timedelta64(round(hour), "h")
        what = f"{WINDOW} h mean current direction" if tide_mean else "current direction"
        fig.suptitle(f"{LABEL} surface salinity and {what} (arrows: black >= {slow} m/s, grey slower), "
                     f"{str(day).replace('T', ' ')}:00 UTC")  # fmt: skip
        fig.savefig(frames / f"f{n_frame:04d}.png", dpi=70)
        plt.close(fig)
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-framerate", "8", "-i", str(frames / "f%04d.png"),
                    "-pix_fmt", "yuv420p", "-vf", "pad=ceil(iw/2)*2:ceil(ih/2)*2", str(run / f"{name}.mp4")],
                   check=True)  # fmt: skip
    print(f"wrote {run / f'{name}.mp4'}")


if __name__ == "__main__":
    main()
