#!/usr/bin/env python
"""Internal wave over the bumps: wavenumbers, frequency, amplitude, from a CROCO history file.

Usage: python analyze.py [history.nc]

Reads U, NFREQ and H0 from make_inputs.py. Writes analysis.json and analysis.png.

The bumps have one wavenumber K. In the middle 4 wavelengths of the full bumps, w at each height is
projected on exp(-iKx). The phase of the result changes with height as m z, and the amplitude says how
the wave grows or decays. omega = N K / sqrt(K^2 + m^2) is compared with U K. Heights are above the mean
floor. One line per time; the values quoted are for the last time.
"""
import json
import re
import sys

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import netCDF4
import numpy as np

src = open("make_inputs.py").read()
par = {k: float(re.search(rf"^{k} = ([0-9.]+)", src, re.M).group(1)) for k in ("U", "NFREQ", "H0")}
U, NF, H0 = par["U"], par["NFREQ"], par["H0"]
DX, WL, DEPTH = 10.0, 160.0, 280.0
K = 2 * np.pi / WL
nc = netCDF4.Dataset(sys.argv[1] if len(sys.argv) > 1 else "khinst_his.nc")
t = np.asarray(nc["scrum_time"][:])
h = np.asarray(nc["h"][1, :])
x = np.asarray(nc["x_rho"][1, :]) if "x_rho" in nc.variables else (np.arange(h.size) - 0.5) * DX
nw = nc["w"].shape[1]
s_w = (np.arange(nw) - (nw - 1)) / (nw - 1)
centre = 0.5 * (x[0] + x[-1])
cols = np.where(np.abs(x - centre) < 2 * WL)[0]
heights = np.arange(4.0, 270.0, 2.0)     # above the mean floor


def wfield(it):
    zeta = np.asarray(nc["zeta"][it, 1, cols])
    w = np.asarray(nc["w"][it, :, 1, cols])
    z = zeta + (zeta + h[cols]) * s_w[:, None]
    out = np.empty((heights.size, cols.size))
    for j in range(cols.size):
        out[:, j] = np.interp(heights - DEPTH, z[:, j], w[:, j], left=np.nan, right=np.nan)
    return out


def proj(w, n):
    return 2.0 / cols.size * (w * np.exp(-1j * n * K * x[cols])).sum(1)


def mean_u(it, lo, hi):
    u = np.asarray(nc["u"][it, :, 1, cols[0]:cols[-1]])
    zu = (np.arange(u.shape[0]) + 0.5) / u.shape[0] * DEPTH
    return float(u[(zu >= lo) & (zu < hi)].mean())


times = [s for s in (600, 900, 1200, 1500, 1800) if s <= t[-1] + 1]
res, cplx = [], {}
fit_lo, fit_hi = 10.0, 90.0
sel = (heights >= fit_lo) & (heights <= fit_hi)
for s in times:
    it = int(np.argmin(np.abs(t - s)))
    w = wfield(it)
    c1, c2, c3 = proj(w, 1), proj(w, 2), proj(w, 3)
    cplx[s] = c1
    a, ph = np.abs(c1), np.unwrap(np.angle(c1))
    m = float(np.polyfit(heights[sel], ph[sel], 1)[0])
    decay = float(-np.polyfit(heights[sel], np.log(np.maximum(a[sel], 1e-12)), 1)[0])
    i20 = int(np.argmin(np.abs(heights - 20)))
    r = dict(t=float(t[it]), m=m, vertical_wavelength=2 * np.pi / abs(m) if m else None,
             omega_from_m=NF * K / np.hypot(K, m), UK=U * K, decay_rate=decay,
             w_at_10m=float(a[np.argmin(np.abs(heights - 10))]), w_at_20m=float(a[i20]),
             harmonic2_over_1_at_20m=float(np.abs(c2[i20]) / max(a[i20], 1e-30)),
             harmonic3_over_1_at_20m=float(np.abs(c3[i20]) / max(a[i20], 1e-30)),
             mean_u_0_90m=mean_u(it, 0, 90), mean_u_all=mean_u(it, 0, DEPTH),
             max_w=float(np.abs(nc["w"][it]).max()), max_u=float(np.abs(nc["u"][it]).max()))
    r["omega_over_UK"] = r["omega_from_m"] / r["UK"] if r["UK"] else None
    r["UK_using_local_u"] = r["mean_u_0_90m"] * K
    res.append(r)
th2 = (NF / U)**2 - K**2 if U else None
out = dict(params=par, K=K, theory=dict(m=float(np.sqrt(th2)) if th2 and th2 > 0 else None,
           decay_rate=float(np.sqrt(-th2)) if th2 and th2 < 0 else None, w_floor=U * K * H0),
           final_max_w=float(np.abs(nc["w"][-1]).max()), results=res)
json.dump(out, open("analysis.json", "w"), indent=1)

ink, ink2, ramp = "#0b0b0b", "#52514e", ["#c6dbef", "#9ecae1", "#6baed6", "#2a78d6", "#0d366b"]
plt.rcParams.update({"figure.facecolor": "#fcfcfb", "axes.facecolor": "#fcfcfb", "axes.edgecolor": ink2,
                     "axes.labelcolor": ink2, "xtick.color": ink2, "ytick.color": ink2, "font.size": 10})
fig, ax = plt.subplots(1, 2, figsize=(9, 5), layout="constrained", sharey=True)
for c, s in zip(ramp[-len(times):], times):
    ax[0].plot(np.abs(cplx[s]), heights, color=c, lw=1.8, label=f"{s} s")
    ax[1].plot(np.unwrap(np.angle(cplx[s])), heights, color=c, lw=1.8)
if th2 and th2 > 0:
    p0 = np.unwrap(np.angle(cplx[times[-1]]))[np.argmin(np.abs(heights - 30))]
    ax[1].plot(p0 + np.sqrt(th2) * (heights - 30), heights, color="#e34948", lw=1.4, ls="--", label="theory slope")
    ax[1].legend(frameon=False)
ax[0].set(xlabel="|w| at wavenumber K (m/s)", ylabel="height above floor (m)")
ax[1].set(xlabel="phase (rad)")
for a_ in ax:
    a_.spines[["top", "right"]].set_visible(False)
ax[0].legend(frameon=False, title="time")
fig.savefig("analysis.png", dpi=140)
print(json.dumps(out["theory"]))
for r in res:
    print(f"t={r['t']:.0f} m={r['m']:.4f} Lz={r['vertical_wavelength']:.0f} omega/UK={r['omega_over_UK'] if r['omega_over_UK'] is None else round(r['omega_over_UK'],3)} "
          f"decay={r['decay_rate']:.4f} w10={r['w_at_10m']:.4f} w20={r['w_at_20m']:.4f} h2={r['harmonic2_over_1_at_20m']:.3f} "
          f"h3={r['harmonic3_over_1_at_20m']:.3f} u_low={r['mean_u_0_90m']:.4f} maxw={r['max_w']:.4f}")
