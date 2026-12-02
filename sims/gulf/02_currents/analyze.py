"""Outputs for a gulf 02 run (see NOTES.md), model vs daily GLORYS12.

Headline:
1. surface current maps, model daily mean vs GLORYS daily mean, days 1, 5, 10, 20 and the last;
2. transport through north-south sections across the slope (h 200-3500 m), daily, model vs GLORYS;
3. movie: surface temperature and surface speed with arrows, hourly (croco_surf.nc).
Diagnostics: MAIN: DONE, s/step; area-mean depth-mean kinetic energy, max |ubar|, mean zeta (first and last 25 h) per
hour; rms T and S vs GLORYS at the surface and 200 m per day; max |ubar| in a 10-cell band per open
edge; max vertical Courant number.

Model daily means: croco_avg.nc (averages over each model day, centred on noon). GLORYS daily means
are placed at noon too (see NOTES.md). Grid is plain lon/lat, so u is east, v north.
Outputs in the run folder: analysis_currents.txt, currents_maps.png, transport.png, diagnostics.png, surface_movie.mp4.
Usage: python analyze.py RUN_DIR
"""

import datetime
import re
import shutil
import subprocess
import sys
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import netCDF4
import numpy as np
from scipy.interpolate import RegularGridInterpolator

HERE = Path(__file__).resolve().parent
RUN = HERE / sys.argv[1]
GRID = HERE / "croco_grd.nc"
GLORYS = (
    HERE.parents[2]
    / "data/ocean/gulf_of_alaska/raw/glorys/glorys12_daily_2022-07-31_2022-09-01.nc"
)
ORIGIN = datetime.datetime(1900, 1, 1)
SECTIONS = {"145.5W (Alaska Current, inflow)": -145.5, "148W (mid-gulf)": -148.0,
            "152.5W (south of Kodiak, Alaskan Stream)": -152.5}  # fmt: skip
SLOPE = (200.0, 3500.0)  # m: depth band counted as "slope" for the transports
STRIDE, ARROW_SCALE = 5, 6.0
BAND = 10  # cells: open-edge band


def clean(a):
    a = np.asarray(a, dtype=float)
    a[np.abs(a) > 900] = np.nan
    return a


def u_rho(u, v):
    """(.., ny, nx-1), (.., ny-1, nx) -> u, v at interior rho points, NaN edges."""
    shape = u.shape[:-1] + (u.shape[-1] + 1,)
    ur, vr = np.full(shape, np.nan), np.full(shape, np.nan)
    ur[..., 1:-1, 1:-1] = 0.5 * (u[..., 1:-1, 1:] + u[..., 1:-1, :-1])
    vr[..., 1:-1, 1:-1] = 0.5 * (v[..., 1:, 1:-1] + v[..., :-1, 1:-1])
    return ur, vr


def z_rho(nc, zeta, h):
    """Depths of rho levels (N, ny, nx), new vertical transform (VertCoordType NEW)."""
    hc, s, cs = (
        float(nc["hc"][:]),
        np.asarray(nc["s_rho"][:]),
        np.asarray(nc["Cs_rho"][:]),
    )
    z0 = (hc * s[:, None, None] + h * cs[:, None, None]) / (hc + h)
    return zeta + (zeta + h) * z0


class Glorys:
    def __init__(self):
        d = netCDF4.Dataset(GLORYS)
        t = d["time"]
        self.days = [
            datetime.date(c.year, c.month, c.day)
            for c in netCDF4.num2date(t[:], t.units)
        ]
        self.lon, self.lat = np.asarray(d["longitude"][:]), np.asarray(d["latitude"][:])
        self.depth = np.asarray(d["depth"][:])
        self.d = d

    def field(self, name, day, level=None):
        k = self.days.index(day)
        a = self.d[name][k] if level is None else self.d[name][k, level]
        return np.ma.filled(a.astype(float), np.nan)

    def to_grid(self, a, lon, lat):
        f = RegularGridInterpolator((self.lat, self.lon), a, bounds_error=False)
        return f(np.column_stack([lat.ravel(), lon.ravel()])).reshape(lon.shape)

    def transport(self, day, lon0, hband_mask_lat, lat_lo, lat_hi):
        """Eastward transport [Sv] through lon0 between lat_lo and lat_hi (GLORYS cells)."""
        i = int(np.abs(self.lon - lon0).argmin())
        j = (self.lat >= lat_lo) & (self.lat <= lat_hi) & hband_mask_lat(self.lat)
        u = self.field("uo", day)[:, j, i]  # (depth, nlat)
        dz = np.diff(
            np.concatenate(
                [[0.0], 0.5 * (self.depth[1:] + self.depth[:-1]), [self.depth[-1]]]
            )
        )
        dy = np.deg2rad(np.diff(self.lat).mean()) * 6.371e6
        return np.nansum(u * dz[:, None]) * dy / 1e6


def read_grid():
    g = netCDF4.Dataset(GRID)
    g.set_auto_mask(False)
    return {k: g[k][:] for k in ("h", "mask_rho", "lon_rho", "lat_rho", "pm", "pn")}


def section_model(grid, ubar, zeta, lon0):
    """Eastward transport [Sv] per record through the u-point column nearest lon0, slope band."""
    lonu = 0.5 * (grid["lon_rho"][:, 1:] + grid["lon_rho"][:, :-1])
    i = int(np.abs(lonu[0] - lon0).argmin())
    h = 0.5 * (grid["h"][:, i] + grid["h"][:, i + 1])
    dy = 0.5 * (1 / grid["pn"][:, i] + 1 / grid["pn"][:, i + 1])
    band = (h >= SLOPE[0]) & (h <= SLOPE[1])
    lat = grid["lat_rho"][:, i]
    d = h + 0.5 * (zeta[:, :, i] + zeta[:, :, i + 1])
    q = np.nansum(np.where(band, ubar[:, :, i] * d * dy, 0.0), axis=1) / 1e6
    return (
        q,
        lat[band].min(),
        lat[band].max(),
        lambda la: np.interp(la, lat, band.astype(float)) > 0.5,
    )


def maps(grid, glo, avg_days, us, vs, path):
    pick = sorted(
        {min(k, len(avg_days) - 1) for k in (0, 4, 9, 19)} | {len(avg_days) - 1}
    )
    fig, axs = plt.subplots(2, len(pick), figsize=(6 * len(pick), 11), squeeze=False)
    lon, lat = grid["lon_rho"], grid["lat_rho"]
    land = np.where(grid["mask_rho"] == 0, 1.0, np.nan)
    sl = np.s_[2:-2:STRIDE, 2:-2:STRIDE]
    for c, k in enumerate(pick):
        day = avg_days[k]
        gu = glo.to_grid(glo.field("uo", day, 0), lon, lat)
        gv = glo.to_grid(glo.field("vo", day, 0), lon, lat)
        for r, (u, v, who) in enumerate(((us[k], vs[k], "model"), (gu, gv, "GLORYS"))):
            ax = axs[r, c]
            im = ax.pcolormesh(
                lon, lat, np.hypot(u, v), cmap="magma", vmin=0, vmax=0.6, shading="auto"
            )
            ax.quiver(
                lon[sl],
                lat[sl],
                u[sl],
                v[sl],
                color="cyan",
                scale=ARROW_SCALE,
                width=0.0025,
            )
            ax.pcolormesh(lon, lat, land, cmap="Greys", vmin=0, vmax=2, shading="auto")
            ax.set_title(f"{who}, daily mean {day} (day {k + 1})", fontsize=10)
            ax.set_aspect(1 / np.cos(np.deg2rad(58)))
            fig.colorbar(im, ax=ax, label="surface speed (m/s)", shrink=0.7)
    fig.tight_layout()
    fig.savefig(path, dpi=100)
    plt.close(fig)


def movie(grid, run, path):
    d = netCDF4.Dataset(run / "croco_surf.nc")
    d.set_auto_mask(False)
    tn, un, vn = "temp", "u", "v"  # croco_surf.nc: surface fields under the 3D names
    secs = d["scrum_time"][:]
    frames = run / "frames_surface"
    shutil.rmtree(frames, ignore_errors=True)
    frames.mkdir()
    lon, lat = grid["lon_rho"], grid["lat_rho"]
    land = np.where(grid["mask_rho"] == 0, 1.0, np.nan)
    sl = np.s_[2:-2:STRIDE, 2:-2:STRIDE]
    for k in range(len(secs)):
        u, v = u_rho(clean(d[un][k]), clean(d[vn][k]))
        fig, axs = plt.subplots(1, 2, figsize=(14, 7))
        im0 = axs[0].pcolormesh(
            lon, lat, clean(d[tn][k]), cmap="RdYlBu_r", vmin=4, vmax=16, shading="auto"
        )
        im1 = axs[1].pcolormesh(
            lon, lat, np.hypot(u, v), cmap="magma", vmin=0, vmax=0.8, shading="auto"
        )
        q = axs[1].quiver(
            lon[sl],
            lat[sl],
            u[sl],
            v[sl],
            color="cyan",
            scale=ARROW_SCALE,
            width=0.0022,
        )
        axs[1].quiverkey(q, 0.84, 1.02, 0.5, "0.5 m/s", labelpos="E", color="k")
        for ax, im, label in (
            (axs[0], im0, "surface temperature (°C)"),
            (axs[1], im1, "surface speed (m/s)"),
        ):
            ax.pcolormesh(lon, lat, land, cmap="Greys", vmin=0, vmax=2, shading="auto")
            fig.colorbar(im, ax=ax, label=label, shrink=0.8)
            ax.set_aspect(1 / np.cos(np.deg2rad(58)))
        when = ORIGIN + datetime.timedelta(seconds=float(secs[k]))
        fig.suptitle(f"gulf {run.name}, {when:%Y-%m-%d %H:%M} UTC (grey = land)")
        fig.savefig(frames / f"f{k:04d}.png", dpi=80)
        plt.close(fig)
    subprocess.run(
        ["ffmpeg", "-y", "-loglevel", "error", "-framerate", "8", "-i", str(frames / "f%04d.png"),
         "-vf", "pad=ceil(iw/2)*2:ceil(ih/2)*2", "-pix_fmt", "yuv420p", str(path)],
        check=True,
    )  # fmt: skip


def log_numbers(run):
    text = (run / "croco.log").read_text()
    m = re.search(r"real\s+(\d+)m([\d.]+)s", text)
    wall = int(m.group(1)) * 60 + float(m.group(2)) if m else float("nan")
    steps = [
        int(x)
        for x in re.findall(r"^\s+(\d+)\s+[\d.]+\s+[\d.E+-]+\s", text, re.MULTILINE)
    ]
    return "MAIN: DONE" in text, wall, (steps[-1] if steps else 0)


def main() -> None:
    grid = read_grid()
    wet = grid["mask_rho"] > 0
    area = 1 / (grid["pm"] * grid["pn"])
    glo = Glorys()
    lines = []

    done, wall, nsteps = log_numbers(RUN)
    lines.append(
        f"MAIN: DONE {done}; wall {wall:.0f} s; {nsteps} steps; {wall / max(nsteps, 1):.3f} s/step"
    )

    a = netCDF4.Dataset(RUN / "croco_avg.nc")
    a.set_auto_mask(False)
    tname = "scrum_time" if "scrum_time" in a.variables else "time"
    avg_days = [
        (ORIGIN + datetime.timedelta(seconds=float(s))).date() for s in a[tname][:]
    ]
    zeta_a, ubar_a = clean(a["zeta"][:]), clean(a["ubar"][:])
    us, vs = u_rho(clean(a["u"][:, -1]), clean(a["v"][:, -1]))

    # 1. maps
    maps(grid, glo, avg_days, us, vs, RUN / "currents_maps.png")
    lines.append(
        f"1. currents_maps.png: model vs GLORYS surface currents, days {', '.join(map(str, avg_days))}"
    )

    # 2. transports
    fig, ax = plt.subplots(figsize=(11, 5))
    lines.append(
        f"2. eastward transport [Sv] over the slope (h {SLOPE[0]:.0f}-{SLOPE[1]:.0f} m), model / GLORYS per day:"
    )
    for (name, lon0), col in zip(SECTIONS.items(), ("C0", "C1", "C2")):
        q, lat_lo, lat_hi, inband = section_model(grid, ubar_a, zeta_a, lon0)
        qg = [glo.transport(day, lon0, inband, lat_lo, lat_hi) for day in avg_days]
        ax.plot(avg_days, q, "-o", color=col, label=f"{name} model")
        ax.plot(avg_days, qg, "--s", color=col, label=f"{name} GLORYS")
        pairs = ", ".join(f"{m:+.2f}/{g:+.2f}" for m, g in zip(q, qg))
        lines.append(f"   {name} ({lat_lo:.2f}-{lat_hi:.2f}N): {pairs}")
    ax.axhline(0, color="k", lw=0.5)
    ax.set_ylabel("eastward transport (Sv); negative = westward")
    ax.legend(fontsize=7)
    fig.autofmt_xdate()
    fig.tight_layout()
    fig.savefig(RUN / "transport.png", dpi=110)
    plt.close(fig)

    # 3. movie
    movie(grid, RUN, RUN / "surface_movie.mp4")
    lines.append(
        "3. surface_movie.mp4 (hourly surface temperature and speed with arrows)"
    )

    # diagnostics
    h = netCDF4.Dataset(RUN / "croco_his.nc")
    h.set_auto_mask(False)
    hours = (h["time"][:] - h["time"][0]) / 3600
    ke, umax, zmean = [], [], []
    for k in range(len(hours)):
        u, v = u_rho(clean(h["ubar"][k]), clean(h["vbar"][k]))
        sp = np.hypot(u, v)
        ok = wet & np.isfinite(sp)
        ke.append(np.sum(0.5 * sp[ok] ** 2 * area[ok]) / np.sum(area[ok]))
        umax.append(np.nanmax(np.where(ok, sp, np.nan)))
        z = clean(h["zeta"][k])
        zmean.append(np.nansum(np.where(wet, z * area, 0)) / np.sum(area[wet]))
    lines.append(f"D. area-mean depth-mean KE (m2/s2): start {ke[0]:.2e}, max {max(ke):.2e} at hour "
                 f"{hours[int(np.argmax(ke))]:.0f}, end {ke[-1]:.2e}; max |ubar| {max(umax):.2f} m/s at hour "
                 f"{hours[int(np.argmax(umax))]:.0f}; mean zeta (25 h mean) {np.mean(zmean[:25]):+.3f} -> {np.mean(zmean[-25:]):+.3f} m")  # fmt: skip
    edges = {
        "west": np.s_[:, 1 : 1 + BAND],
        "east": np.s_[:, -1 - BAND : -1],
        "south": np.s_[1 : 1 + BAND, :],
    }
    ub, vb = u_rho(clean(h["ubar"][:]), clean(h["vbar"][:]))
    sp = np.hypot(ub, vb)
    for e, s in edges.items():
        lines.append(
            f"D. {e} edge band ({BAND} cells): max |ubar| {np.nanmax(sp[(slice(None),) + s]):.2f} m/s"
        )
    if "omega" in h.variables:
        cmax = 0.0
        for k in range(len(hours)):
            zw = clean(h["omega"][k])
            zr = z_rho(a, clean(h["zeta"][k]), grid["h"])
            hz = np.abs(
                np.diff(
                    np.concatenate(
                        [
                            -grid["h"][None],
                            0.5 * (zr[1:] + zr[:-1]),
                            clean(h["zeta"][k])[None],
                        ]
                    ),
                    axis=0,
                )
            )
            dt = float(
                re.search(
                    r"^\s+\d+\s+(\d+)\s+\d+\s+\d+",
                    (RUN / "croco.in").read_text(),
                    re.MULTILINE,
                ).group(1)
            )
            c = np.abs(0.5 * (zw[1:] + zw[:-1])) * dt / np.where(hz > 0, hz, np.nan)
            cmax = max(cmax, float(np.nanmax(c)))
        lines.append(f"D. max vertical Courant |omega| dt / Hz: {cmax:.2f}")
    for label, depth in (("surface", None), ("200 m", 200.0)):
        rows = []
        for k, day in enumerate(avg_days):
            out = []
            for name, gname in (("temp", "thetao"), ("salt", "so")):
                m = clean(a[name][k])
                if depth is None:
                    mv, gv = (
                        m[-1],
                        glo.to_grid(
                            glo.field(gname, day, 0), grid["lon_rho"], grid["lat_rho"]
                        ),
                    )
                    sel = wet
                else:
                    zr = z_rho(a, zeta_a[k], grid["h"])
                    sel = wet & (grid["h"] > depth + 10)
                    mv = np.full(grid["h"].shape, np.nan)
                    jj, ii = np.nonzero(sel)
                    for j, i in zip(jj, ii):
                        mv[j, i] = np.interp(-depth, zr[:, j, i], m[:, j, i])
                    lev = int(np.abs(glo.depth - depth).argmin())
                    gv = glo.to_grid(
                        glo.field(gname, day, lev), grid["lon_rho"], grid["lat_rho"]
                    )
                diff = (mv - gv)[sel]
                out.append(np.sqrt(np.nanmean(diff**2)))
            rows.append(f"{day} T {out[0]:.2f} S {out[1]:.3f}")
        lines.append(f"D. rms model - GLORYS at {label}: " + "; ".join(rows))

    fig, axs = plt.subplots(3, 1, figsize=(11, 8), sharex=True)
    for ax, ser, lab in zip(
        axs,
        (ke, umax, zmean),
        ("area-mean depth-mean KE (m²/s²)", "max |ubar| (m/s)", "mean zeta (m)"),
    ):
        ax.plot(hours, ser)
        ax.set_ylabel(lab, fontsize=8)
    axs[-1].set_xlabel("hours after start")
    fig.tight_layout()
    fig.savefig(RUN / "diagnostics.png", dpi=110)
    plt.close(fig)

    (RUN / "analysis_currents.txt").write_text("\n".join(lines) + "\n")
    print("\n".join(lines))


if __name__ == "__main__":
    main()
