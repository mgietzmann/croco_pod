"""Cook Inlet surface currents in April 2022 (04c + 04d hourly surface files). Plan: ../NOTES.md,
"Analysis: Cook Inlet surface currents".

1. Tidal strength: maximum hourly surface speed, springs (Apr 17-20) and neaps (Apr 9-12).
2. Points: hourly speed and Godin-filtered u, v over the month; utide M2 S2 N2 K1 O1 ellipses; peak speed
   at springs / neaps; month-mean drift as plain mean, Godin mean and utide mean.
3. Drift map: month-mean surface current (plain mean of hourly values).
4. Movies: hourly speed + arrows Apr 18-19 (springs); Godin-filtered drift over the month (3-hourly).

Surface u, v are averaged to rho points (grid angle 0: u east, v north). A cell is dry in an hour when its
surface salt is written as -999; dry hours are left out (NaN). Dry faces (u, v written as
+-999) are dropped before averaging the two faces to the rho point. Godin filter: 24-24-25 h running means as
one 71 h kernel, NaN-aware (needs >= 90 % of the kernel weight wet), 35 h lost at each end.

Usage: python cook_currents.py    (from anywhere) -> files in this folder
"""

import shutil
import subprocess
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import netCDF4
import numpy as np
import utide
from scipy.ndimage import convolve1d

HERE = Path(__file__).resolve().parent
RIV = HERE.parent / "04_rivers"
SURF = [RIV / "04c_20days/croco_surf.nc", RIV / "04d_apr21-30/croco_surf.nc"]
GRID = RIV / "sources_2022-04/croco_grd_rivers.nc"
BOX = (-154.3, -149.2, 58.9, 61.6)
T0 = np.datetime64("2022-04-01T01:00")  # first surface record
POINTS = {  # name: (lat, lon) target; the deepest wet cell within 2 cells is used
    "Off Anchorage": (61.22, -150.05),
    "Forelands": (60.72, -151.45),
    "Mid-inlet": (60.25, -152.00),
    "Kennedy Entrance": (59.05, -151.95),
}
SPRINGS = ("2022-04-17", "2022-04-21")  # [start, end)
NEAPS = ("2022-04-09", "2022-04-13")
CONSTIT = ["M2", "S2", "N2", "K1", "O1"]


# --- data ------------------------------------------------------------------


def load():
    with netCDF4.Dataset(GRID) as g:
        g.set_auto_mask(False)
        lat, lon = g["lat_rho"][:], g["lon_rho"][:]
        h, mask = g["h"][:], g["mask_rho"][:] > 0
    inbox = (lon >= BOX[0]) & (lon <= BOX[1]) & (lat >= BOX[2]) & (lat <= BOX[3])
    jj, ii = np.where(inbox)
    j0, j1, i0, i1 = jj.min(), jj.max() + 1, max(ii.min(), 1), ii.max() + 1
    us, vs, dry = [], [], []
    for f in SURF:
        with netCDF4.Dataset(f) as d:
            d.set_auto_mask(False)
            u = d["u"][:, j0:j1, i0 - 1 : i1]  # u-points on both sides of each rho cell
            v = d["v"][:, j0 - 1 : j1, i0:i1]
            s = d["salt"][:, j0:j1, i0:i1]
        u = np.where(np.abs(u) > 900, np.nan, u).astype(np.float32)  # dry faces: +-999
        v = np.where(np.abs(v) > 900, np.nan, v).astype(np.float32)
        with np.errstate(invalid="ignore"):  # mean of the two faces, or the one that is wet
            us.append(np.nanmean(np.stack([u[:, :, 1:], u[:, :, :-1]]), axis=0))
            vs.append(np.nanmean(np.stack([v[:, 1:, :], v[:, :-1, :]]), axis=0))
        dry.append(np.abs(s) > 900)
    u, v = (np.concatenate(x).astype(np.float32) for x in (us, vs))
    dry = np.concatenate(dry)
    sl = (slice(j0, j1), slice(i0, i1))
    land = ~mask[sl]
    u[:, land] = np.nan
    v[:, land] = np.nan
    u[dry] = np.nan
    v[dry] = np.nan
    t = T0 + np.arange(u.shape[0]) * np.timedelta64(1, "h")
    return dict(t=t, u=u, v=v, dry=dry, lat=lat[sl], lon=lon[sl], h=h[sl], land=land)


def hours(t, span):
    a, b = (np.datetime64(x) for x in span)
    return (t >= a) & (t < b)


def godin(x):
    """Godin 24-24-25 h low-pass along axis 0, NaN-aware; returns (filtered, valid slice of time)."""
    k = np.convolve(np.convolve(np.ones(24) / 24, np.ones(24) / 24), np.ones(25) / 25)  # 71 taps
    ok = np.isfinite(x)
    num = convolve1d(np.where(ok, x, 0), k, axis=0, mode="constant")
    den = convolve1d(ok.astype(np.float32), k, axis=0, mode="constant")
    out = np.where(den >= 0.9, num / np.maximum(den, 1e-9), np.nan)
    half = len(k) // 2
    return out[half:-half], slice(half, x.shape[0] - half)


def pick_points(D):
    out = {}
    for name, (la, lo) in POINTS.items():
        dd = (D["lat"] - la) ** 2 + ((D["lon"] - lo) * np.cos(np.radians(la))) ** 2
        j, i = np.unravel_index(np.argmin(dd), dd.shape)
        win = (slice(max(j - 2, 0), j + 3), slice(max(i - 2, 0), i + 3))
        hh = np.where(D["land"][win], -np.inf, D["h"][win])
        dj, di = np.unravel_index(np.argmax(hh), hh.shape)
        out[name] = (win[0].start + dj, win[1].start + di)
    return out


# --- figures ---------------------------------------------------------------


def map_axes(ax, D, title):
    ax.set_facecolor("0.8")
    ax.set_xlim(BOX[0], BOX[1])
    ax.set_ylim(BOX[2], BOX[3])
    ax.set_aspect(1 / np.cos(np.radians(60.2)))
    ax.set_title(title, fontsize=10)


def mark_points(ax, D, P):
    for name, (j, i) in P.items():
        ax.plot(D["lon"][j, i], D["lat"][j, i], "o", mfc="none", mec="m", ms=7, mew=1.5)
        ax.annotate(name, (D["lon"][j, i], D["lat"][j, i]), xytext=(4, 4),
                    textcoords="offset points", color="m", fontsize=7)


def fig_tidal_strength(D, P):
    spd = np.hypot(D["u"], D["v"])
    fig, axs = plt.subplots(1, 2, figsize=(12, 6.5), constrained_layout=True)
    for ax, (label, span) in zip(axs, (("springs Apr 17-20", SPRINGS), ("neaps Apr 9-12", NEAPS))):
        mx = np.nanmax(spd[hours(D["t"], span)], axis=0)
        pc = ax.pcolormesh(D["lon"], D["lat"], mx, cmap="viridis", vmin=0, vmax=3.5, shading="auto")
        map_axes(ax, D, f"max hourly surface speed, {label}")
        mark_points(ax, D, P)
    fig.colorbar(pc, ax=axs, label="m/s", shrink=0.8)
    fig.savefig(HERE / "cook_tidal_speed.png", dpi=110)
    plt.close(fig)


def unit_arrows(ax, D, u, v, stride, color):
    """Direction-only arrows (unit length) every `stride` cells; speed is shown by the shading."""
    sl = (slice(None, None, stride), slice(None, None, stride))
    uu, vv = u[sl], v[sl]
    with np.errstate(invalid="ignore", divide="ignore"):
        sp = np.hypot(uu, vv)
        ax.quiver(D["lon"][sl], D["lat"][sl], uu / sp, vv / sp, color=color, angles="uv",
                  pivot="middle", scale=45, width=0.0022, headwidth=4)


def fig_drift(D, P, um, vm, frac_dry):
    fig, ax = plt.subplots(figsize=(8, 7.5), constrained_layout=True)
    sp = np.hypot(um, vm)
    pc = ax.pcolormesh(D["lon"], D["lat"], sp, cmap="viridis", vmin=0, vmax=0.5, shading="auto")
    often = np.where((frac_dry > 0.1) & ~D["land"], 1.0, np.nan)
    ax.pcolormesh(D["lon"], D["lat"], often, cmap="Greys", vmin=0, vmax=2, shading="auto")
    unit_arrows(ax, D, um, vm, 3, "w")
    map_axes(ax, D, "month-mean surface current (Eulerian), Apr 1-30 2022\n"
             "shading: mean speed; arrows: direction only; grey: land, darker grey: dry > 10 % of hours")
    mark_points(ax, D, P)
    fig.colorbar(pc, ax=ax, label="mean speed [m/s]", shrink=0.8)
    fig.savefig(HERE / "cook_drift_mean.png", dpi=110)
    plt.close(fig)


def fig_points(D, P, uf, vf, tf, fits):
    fig, axs = plt.subplots(len(P), 1, figsize=(12, 2.6 * len(P)), sharex=True, constrained_layout=True)
    for ax, (name, (j, i)) in zip(axs, P.items()):
        sp = np.hypot(D["u"][:, j, i], D["v"][:, j, i])
        ax.plot(D["t"], sp, color="0.7", lw=0.6, label="hourly speed")
        ax.set_ylabel("speed [m/s]")
        ax2 = ax.twinx()
        ax2.plot(tf, uf[:, j, i], "C0", label="Godin u (east)")
        ax2.plot(tf, vf[:, j, i], "C3", label="Godin v (north)")
        ax2.axhline(0, color="k", lw=0.5)
        ax2.set_ylabel("drift [m/s]")
        for span, c in ((SPRINGS, "y"), (NEAPS, "c")):
            ax.axvspan(np.datetime64(span[0]), np.datetime64(span[1]), color=c, alpha=0.12)
        m2 = fits[name]["Lsmaj"].get("M2", np.nan)
        ax.set_title(f"{name} ({D['lat'][j, i]:.3f}N {-D['lon'][j, i]:.3f}W, h {D['h'][j, i]:.0f} m), "
                     f"M2 major axis {m2:.2f} m/s", fontsize=9)
        if ax is axs[0]:
            ax.legend(loc="upper left", fontsize=7)
            ax2.legend(loc="upper right", fontsize=7)
    fig.savefig(HERE / "cook_points.png", dpi=110)
    plt.close(fig)


def movie(D, name, frames_idx, getter, title, vmax, scale, stride, fps):
    frames = HERE / f"frames_{name}"
    shutil.rmtree(frames, ignore_errors=True)
    frames.mkdir()
    for n, k in enumerate(frames_idx):
        u, v, t = getter(k)
        fig, ax = plt.subplots(figsize=(8, 7.5), constrained_layout=True)
        pc = ax.pcolormesh(D["lon"], D["lat"], np.hypot(u, v), cmap="viridis", vmin=0, vmax=vmax,
                           shading="auto")
        unit_arrows(ax, D, u, v, stride, "w")
        map_axes(ax, D, f"{title}\n{str(t)[:16]} UTC")
        fig.colorbar(pc, ax=ax, label="speed [m/s]", shrink=0.8)
        fig.savefig(frames / f"f{n:04d}.png", dpi=80)
        plt.close(fig)
    out = HERE / f"{name}.mp4"
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-framerate", str(fps), "-i",
                    str(frames / "f%04d.png"), "-vf", "scale=trunc(iw/2)*2:trunc(ih/2)*2",
                    "-pix_fmt", "yuv420p", str(out)], check=True)
    shutil.rmtree(frames)


# --- numbers ---------------------------------------------------------------


def direction(u, v):
    """Compass direction the current flows towards [deg, 0 = north, 90 = east]."""
    return np.degrees(np.arctan2(u, v)) % 360


def fit_point(D, j, i, lat):
    u, v = D["u"][:, j, i].astype(float), D["v"][:, j, i].astype(float)
    ok = np.isfinite(u) & np.isfinite(v)
    tday = (D["t"][ok] - np.datetime64("2022-01-01")) / np.timedelta64(1, "D")
    c = utide.solve(tday, u[ok], v[ok], lat=lat, constit=CONSTIT, method="ols", epoch="2022-01-01",
                    conf_int="none", trend=False, verbose=False)
    return dict(umean=float(c.umean), vmean=float(c.vmean), Lsmaj=dict(zip(c.name, c.Lsmaj)),
                Lsmin=dict(zip(c.name, c.Lsmin)), theta=dict(zip(c.name, c.theta)), wet=int(ok.sum()))


def report(D, P, um, vm, uf, vf, fits):
    sp = np.hypot(D["u"], D["v"])
    L = ["Cook Inlet surface currents, April 2022 (04c + 04d hourly surface files, 719 h)", ""]
    L.append("Points (deepest wet cell within 2 cells of the target):")
    for name, (j, i) in P.items():
        f = fits[name]
        spr = np.nanmax(sp[hours(D["t"], SPRINGS), j, i])
        nep = np.nanmax(sp[hours(D["t"], NEAPS), j, i])
        L.append(f"  {name}: {D['lat'][j, i]:.3f}N {-D['lon'][j, i]:.3f}W, h {D['h'][j, i]:.1f} m, "
                 f"wet {f['wet']} of {len(D['t'])} h")
        L.append(f"    peak hourly surface speed: springs {spr:.2f} m/s, neaps {nep:.2f} m/s")
        for label, (a, b) in (("plain mean", (um[j, i], vm[j, i])),
                              ("Godin mean", (np.nanmean(uf[:, j, i]), np.nanmean(vf[:, j, i]))),
                              ("utide mean", (f["umean"], f["vmean"]))):
            L.append(f"    drift {label:10s}: {np.hypot(a, b):.3f} m/s towards {direction(a, b):3.0f} deg "
                     f"(u {a:+.3f}, v {b:+.3f})")
        ell = ", ".join(f"{k} {f['Lsmaj'][k]:.2f}/{f['Lsmin'][k]:+.2f} @{f['theta'][k]:.0f}"
                        for k in CONSTIT)
        L.append(f"    utide ellipses major/minor [m/s] @ inclination [deg from east]: {ell}")
    return "\n".join(L)


def main():
    D = load()
    P = pick_points(D)
    frac_dry = D["dry"].mean(axis=0)
    with np.errstate(invalid="ignore"):
        um, vm = np.nanmean(D["u"], axis=0), np.nanmean(D["v"], axis=0)
    uf, sl = godin(D["u"])
    vf, _ = godin(D["v"])
    tf = D["t"][sl]
    fits = {name: fit_point(D, j, i, float(D["lat"][j, i])) for name, (j, i) in P.items()}
    text = report(D, P, um, vm, uf, vf, fits)
    (HERE / "cook_currents.txt").write_text(text + "\n")
    print(text)
    fig_tidal_strength(D, P)
    fig_drift(D, P, um, vm, frac_dry)
    fig_points(D, P, uf, vf, tf, fits)
    spr = np.where(hours(D["t"], ("2022-04-18", "2022-04-20")))[0]
    movie(D, "cook_springs_hourly", spr, lambda k: (D["u"][k], D["v"][k], D["t"][k]),
          "hourly surface current, springs", 3.5, 40, 3, 4)
    movie(D, "cook_drift_godin", range(0, len(tf), 3), lambda k: (uf[k], vf[k], tf[k]),
          "Godin-filtered (tide removed) surface current", 0.5, 3, 3, 8)


if __name__ == "__main__":
    main()
