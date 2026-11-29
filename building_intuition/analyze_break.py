#!/usr/bin/env python
"""Wave steepening and breaking over the bumps (Q4, Q5), from a CROCO history file.

Usage (in a sim folder): python analyze.py [history.nc]      (this file is copied there as analyze.py)

Reads U, NFREQ, H0 and, if present, ZC (current falls to 0 at ZC) or NTOP/ZN (N rises to NTOP at ZN) from
make_inputs.py (ZB: height where the N ramp starts, default 0), so the background U(z) and N(z) are the ones the inputs were made with.

Measured, at heights above the mean floor, from the middle 4 wavelengths of the full bumps, at wavenumber K:
  - lift: density change at K divided by the background gradient rho0 N(z)^2 / g
  - m: rate of change of the phase of w at K with height (fitted over 10 m), so vertical wavelength 2 pi / |m|
  - steepness: |m| times the lift
Each quantity is averaged over +-150 s around the listed times (amplitudes as rms, m as mean).
Inversions: cells anywhere in the box where density is lower below than above by more than 1e-4 kg/m3, counted only
more than 20 m above the mean floor, for every record.
Theory (linear, slowly varying, f = 0): m^2 = N^2 / U^2 - K^2, lift = H0 sqrt(m0 U0^2 / (m U^2)) from a constant
momentum flux, arrival time from the vertical group velocity U K m / (K^2 + m^2).
Writes analysis.json and analysis.png.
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


def par(name, default=None):
    m = re.search(rf"^{name} = ([0-9.eE+-]+)", src, re.M)
    return float(m.group(1)) if m else default


U0, N0, H0 = par("U"), par("NFREQ"), par("H0")
ZC, NTOP, ZN, ZB = par("ZC"), par("NTOP"), par("ZN"), par("ZB", 0.0)
DX, WL, DEPTH, RHO0, G = 10.0, 160.0, 280.0, 1000.0, 9.81
K = 2 * np.pi / WL


def u_bg(zab):
    return U0 * np.clip(1.0 - zab / ZC, 0.0, None) if ZC else np.full_like(zab, U0)


def n_bg(zab):
    return N0 + (NTOP - N0) * np.clip((zab - ZB) / ZN, 0.0, 1.0) if NTOP else np.full_like(zab, N0)


# Theory along the path
zt = np.arange(0.0, 280.0, 0.5)
ut, nt = u_bg(zt), n_bg(zt)
m2 = np.where(ut > 1e-6, nt**2 / np.maximum(ut, 1e-6)**2 - K**2, np.nan)
mt = np.sqrt(np.where(m2 > 0, m2, np.nan))
lift_t = H0 * np.sqrt(mt[0] * ut[0]**2 / (mt * ut**2))
steep_t = mt * lift_t
cg = ut * K * mt / (K**2 + mt**2)
arr_t = np.concatenate([[0.0], np.cumsum(np.diff(zt) / (0.5 * (cg[1:] + cg[:-1])))])
ib = int(np.nanargmax(steep_t >= 1)) if np.nanmax(steep_t) >= 1 else None
theory = dict(m_floor=float(mt[0]), steep_floor=float(steep_t[0]), steep_max=float(np.nanmax(steep_t)),
              break_height=float(zt[ib]) if ib is not None else None,
              break_time=float(arr_t[ib]) if ib is not None else None)

nc = netCDF4.Dataset(sys.argv[1] if len(sys.argv) > 1 else "khinst_his.nc")
t = np.asarray(nc["scrum_time"][:])
h = np.asarray(nc["h"][1, :])
x = (np.arange(h.size) - 0.5) * DX
nw = nc["w"].shape[1]
s_w = (np.arange(nw) - (nw - 1)) / (nw - 1)
nr = nw - 1
s_r = (np.arange(nr) + 0.5) / nr - 1.0
cols = np.where(np.abs(x - 0.5 * (x[0] + x[-1])) < 2 * WL)[0]
zh = np.arange(H0 + 2.0, 272.0, 2.0)                  # heights above the mean floor
flat = int(np.argmin(np.abs(h - DEPTH) + (np.arange(h.size) < 5) * 1e9))
r_init = np.asarray(nc["temp"][0, :, 1, flat])
z_init = float(nc["zeta"][0, 1, flat]) + (float(nc["zeta"][0, 1, flat]) + h[flat]) * s_r
grad = RHO0 * n_bg(zh)**2 / G


def snapshot(it):
    zeta = np.asarray(nc["zeta"][it, 1, cols])
    w = np.asarray(nc["w"][it, :, 1, cols])
    r = np.asarray(nc["temp"][it, :, 1, cols])
    zw = zeta + (zeta + h[cols]) * s_w[:, None]
    zr = zeta + (zeta + h[cols]) * s_r[:, None]
    W = np.array([np.interp(zh - DEPTH, zw[:, j], w[:, j]) for j in range(cols.size)]).T
    R = np.array([np.interp(zh - DEPTH, zr[:, j], r[:, j]) for j in range(cols.size)]).T
    R -= np.interp(zh - DEPTH, z_init, r_init)[:, None]
    e = np.exp(-1j * K * x[cols])
    return 2.0 / cols.size * (W * e).sum(1), 2.0 / cols.size * (R * e).sum(1)


def local_m(cw):
    ph = np.unwrap(np.angle(cw))
    out = np.full(zh.size, np.nan)
    for i in range(2, zh.size - 2):
        out[i] = np.polyfit(zh[i - 2:i + 3], ph[i - 2:i + 3], 1)[0]
    return out


# Inversions, every record
inv_n, inv_zmin, inv_zmed = [], [], []
for it in range(t.size):
    zeta = np.asarray(nc["zeta"][it, 1, :])
    r = np.asarray(nc["temp"][it, :, 1, :])
    zab = (zeta + (zeta + h) * s_w[1:-1, None]) + DEPTH          # height of the interface between cells k and k+1
    bad = (np.diff(r, axis=0) > 1e-4) & (zab > 20.0)
    inv_n.append(int(bad.sum()))
    inv_zmin.append(float(zab[bad].min()) if bad.any() else None)
    inv_zmed.append(float(np.median(zab[bad])) if bad.any() else None)
first = next((i for i, n in enumerate(inv_n) if n > 0), None)

times = [s for s in range(600, int(t[-1]) + 1, 600)]
res = []
prof = {}
for s in times:
    idx = np.where(np.abs(t - s) <= 150.0)[0]
    W, R, M = [], [], []
    for it in idx:
        cw, cr = snapshot(it)
        W.append(np.abs(cw))
        R.append(np.abs(cr))
        M.append(local_m(cw))
    wamp = np.sqrt(np.mean(np.square(W), 0))
    lift = np.sqrt(np.mean(np.square(R), 0)) / grad
    m = np.abs(np.nanmean(M, 0))
    m[wamp < 0.05 * wamp[:5].mean()] = np.nan                      # phase meaningless where the wave is absent
    steep = m * lift
    prof[s] = dict(lift=lift, Lz=2 * np.pi / m, steep=steep, w=wamp)
    k = int(np.nanargmax(steep)) if np.isfinite(steep).any() else None
    res.append(dict(t=s, w_floor=float(wamp[0]), lift_floor=float(lift[0]),
                    steep_max=float(steep[k]) if k is not None else None,
                    steep_max_height=float(zh[k]) if k is not None else None,
                    Lz_at={str(int(zz)): (float(2 * np.pi / m[np.argmin(np.abs(zh - zz))])
                                          if np.isfinite(m[np.argmin(np.abs(zh - zz))]) else None)
                           for zz in (20, 50, 86, 100, 150, 200)},
                    inversions=int(inv_n[int(np.argmin(np.abs(t - s)))])))

out = dict(params=dict(U=U0, NFREQ=N0, H0=H0, ZC=ZC, NTOP=NTOP, ZN=ZN), theory=theory,
           first_inversion_time=float(t[first]) if first is not None else None,
           first_inversion_height=inv_zmin[first] if first is not None else None,
           max_inversions=int(max(inv_n)), max_inversions_time=float(t[int(np.argmax(inv_n))]),
           results=res, inversions=dict(t=t.tolist(), n=inv_n, zmin=inv_zmin, zmed=inv_zmed))
json.dump(out, open("analysis.json", "w"), indent=1)

ink2 = "#52514e"
ramp = ["#c6dbef", "#9ecae1", "#6baed6", "#4292c6", "#2a78d6", "#1f5fb0", "#174a8c", "#0d366b", "#08254a", "#041833"]
plt.rcParams.update({"figure.facecolor": "#fcfcfb", "axes.facecolor": "#fcfcfb", "axes.edgecolor": ink2,
                     "axes.labelcolor": ink2, "xtick.color": ink2, "ytick.color": ink2, "font.size": 9})
fig, ax = plt.subplots(1, 4, figsize=(14, 5), layout="constrained")
cs = ramp[-len(times):] if len(times) <= len(ramp) else plt.cm.Blues(np.linspace(0.3, 1, len(times)))
for c, s in zip(cs, times):
    p_ = prof[s]
    ax[0].plot(p_["Lz"], zh, color=c, lw=1.5, label=f"{s} s")
    ax[1].plot(p_["lift"], zh, color=c, lw=1.5)
    ax[2].plot(p_["steep"], zh, color=c, lw=1.5)
for a_, th in zip(ax[:3], (2 * np.pi / mt, lift_t, steep_t)):
    a_.plot(th, zt, color="#e34948", lw=1.3, ls="--", label="theory")
ax[2].axvline(1.0, color=ink2, lw=0.8, ls=":")
ax[0].set(xlabel="vertical wavelength (m)", ylabel="height above mean floor (m)", xlim=(0, 200))
ax[1].set(xlabel="lift (m)", xlim=(0, 3 * H0))
ax[2].set(xlabel="steepness = m x lift", xlim=(0, 2))
ax[0].legend(frameon=False, fontsize=8)
tt = np.asarray(t)
zm = np.array([np.nan if v is None else v for v in inv_zmin])
ax[3].plot(tt, zm, ".", color="#2a78d6", ms=3, label="lowest inverted cell")
ax3 = ax[3].twinx()
ax3.plot(tt, inv_n, color=ink2, lw=1, label="number of inverted cells")
ax[3].set(xlabel="time (s)", ylabel="height of lowest inversion (m)", ylim=(0, 280))
ax3.set_ylabel("inverted cells (above 20 m)")
if theory["break_time"]:
    ax[3].plot([theory["break_time"]], [theory["break_height"]], "x", color="#e34948", ms=9, label="theory: steepness 1")
ax[3].legend(frameon=False, fontsize=8, loc="upper left")
for a_ in ax:
    a_.spines[["top"]].set_visible(False)
fig.savefig("analysis.png", dpi=130)

print("theory:", json.dumps(theory))
print(f"first inversion above 20 m: t = {out['first_inversion_time']} s at {out['first_inversion_height']} m; "
      f"most inverted cells {out['max_inversions']} at {out['max_inversions_time']:.0f} s")
for r in res:
    print(f"t={r['t']:5d} w_floor={r['w_floor']:.4f} lift_floor={r['lift_floor']:.2f} "
          f"steep_max={r['steep_max'] if r['steep_max'] is None else round(r['steep_max'], 2)} at "
          f"{r['steep_max_height']} m  Lz={ {k: (None if v is None else round(v)) for k, v in r['Lz_at'].items()} } "
          f"inv={r['inversions']}")
