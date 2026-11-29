#!/usr/bin/env python
"""Compare the Q1-Q3 sims on one footing. Writes compare.json.

Usage: python compare.py

Differs from each sim's analyze.py in three ways. Heights start 2 m above the tallest bump, so no height is below
the floor (analyze.py starts at 4 m, which gives NaN when h0 >= 5 m). The fit for m and for the decay covers the
same 80 m starting there. Each quantity is also averaged over the 1200-1800 s records to smooth out the surface slosh.
The projection is the same: w on exp(-inKx) over the middle 4 wavelengths (n = 1, 2, 3).
Also counts density inversions: cells where the tracer (sigma-theta) decreases downward by more than 1e-4 kg/m3.
"""
import json
import re

import netCDF4
import numpy as np

SIMS = ["q01_single_k/sim_a_reference", "q01_single_k/sim_b_no_current", "q02_vary_n/sim_a_n014", "q02_vary_n/sim_b_n0112",
        "q02_vary_n/sim_c_n008", "q02_vary_n/sim_d_n004", "q03_vary_height/sim_a_h1p25", "q03_vary_height/sim_b_h5",
        "q03_vary_height/sim_c_h10", "q03_vary_height/sim_d_h20"]
DX, WL, DEPTH = 10.0, 160.0, 280.0
K = 2 * np.pi / WL
out = {}
for s in SIMS:
    src = open(f"{s}/make_inputs.py").read()
    U, NF, H0 = (float(re.search(rf"^{k} = ([0-9.]+)", src, re.M).group(1)) for k in ("U", "NFREQ", "H0"))
    nc = netCDF4.Dataset(f"{s}/khinst_his.nc")
    t = np.asarray(nc["scrum_time"][:])
    h = np.asarray(nc["h"][1, :])
    x = (np.arange(h.size) - 0.5) * DX
    nw = nc["w"].shape[1]
    s_w = (np.arange(nw) - (nw - 1)) / (nw - 1)
    s_r = 0.5 * (s_w[1:] + s_w[:-1])
    cols = np.where(np.abs(x - 0.5 * (x[0] + x[-1])) < 2 * WL)[0]
    lo = max(10.0, H0 + 2.0)
    z_ = np.arange(lo, lo + 80.1, 2.0)
    acc = {1: [], 2: [], 3: []}
    inv, ulow = [], []
    for it in np.where((t >= 1199) & (t <= 1801))[0][::2]:
        zeta = np.asarray(nc["zeta"][it, 1, cols])
        w = np.asarray(nc["w"][it, :, 1, cols])
        z = zeta + (zeta + h[cols]) * s_w[:, None]
        ww = np.array([np.interp(z_ - DEPTH, z[:, j], w[:, j]) for j in range(cols.size)]).T
        for n in acc:
            acc[n].append(2.0 / cols.size * (ww * np.exp(-1j * n * K * x[cols])).sum(1))
        rho = np.asarray(nc["temp"][it, :, 1, cols])
        inv.append(int((np.diff(rho, axis=0) > 1e-4).sum()))
        u = np.asarray(nc["u"][it, :, 1, cols])
        zu = (zeta + h[cols]) * s_r[:, None] + DEPTH
        ulow.append(float(u[(zu > lo) & (zu < lo + 80)].mean()))
    c1, c2, c3 = (np.array(acc[n]) for n in (1, 2, 3))
    m = [float(np.polyfit(z_, np.unwrap(np.angle(c)), 1)[0]) for c in c1]
    dec = [float(-np.polyfit(z_, np.log(np.abs(c) + 1e-30), 1)[0]) for c in c1]
    band = lambda c: np.sqrt((np.abs(c)**2).mean(1))
    mm, ms = float(np.mean(m)), float(np.std(m))
    r2 = NF**2 / U**2 - K**2 if U else None
    out[s] = dict(U=U, N=NF, h0=H0, lo=lo, m_mean=mm, m_std=ms, m_theory=float(np.sqrt(r2)) if r2 and r2 > 0 else None,
                  decay_mean=float(np.mean(dec)), decay_std=float(np.std(dec)),
                  decay_theory=float(np.sqrt(-r2)) if r2 and r2 < 0 else None,
                  omega_over_UK=float(NF * K / np.hypot(K, mm) / (U * K)) if U else None,
                  omega_over_ulowK=float(NF * K / np.hypot(K, mm) / (np.mean(ulow) * K)) if U else None,
                  w1_lo=float(np.abs(c1[:, 0]).mean()), w1_band=float(band(c1).mean()), w2_band=float(band(c2).mean()),
                  w3_band=float(band(c3).mean()), UKh0=U * K * H0, u_band=float(np.mean(ulow)),
                  inversions_mean=float(np.mean(inv)), cells=int(cols.size * (nw - 2)),
                  max_w_last=float(np.abs(nc["w"][-1]).max()), max_u_last=float(np.abs(nc["u"][-1]).max()),
                  maxw_series=[float(np.abs(nc["w"][i]).max()) for i in np.where(np.isin(np.round(t), [600, 1200, 1800]))[0]])
    r = out[s]
    print(s, f"lo={lo:g} m={mm:.4f}+-{ms:.4f} th={r['m_theory']} om/UK={r['omega_over_UK']} dec={r['decay_mean']:.4f}+-{r['decay_std']:.4f} th={r['decay_theory']}"
          f"\n   w1_lo={r['w1_lo']:.4g} w1={r['w1_band']:.4g} w2={r['w2_band']:.4g} w3={r['w3_band']:.4g} UKh0={r['UKh0']:.4g} u={r['u_band']:.4f} om/uK={r['omega_over_ulowK']}"
          f" inv={r['inversions_mean']:.1f}/{r['cells']} maxw={r['maxw_series']} maxu={r['max_u_last']:.3g}", flush=True)
json.dump(out, open("compare.json", "w"), indent=1)
