#!/usr/bin/env python
"""Write croco_grd.nc, croco_ini.nc and croco_bry.nc for one building_intuition sim.

Wavy bottom, pinned current through open west/east edges.
Q6 (sim a): N is NFREQ from the floor (troughs included) up to ZB above the mean floor, then rises linearly
to NTOP over the next ZN metres (the same ramp as Q5 sim a, moved up by ZB), constant above. Density is the integral of rho0 N^2 / g.
LLM, MMM and N must match param.h. The sim-specific numbers are at the top.

    python make_inputs.py
"""
import numpy as np
from netCDF4 import Dataset

# --- this sim -----------------------------------------------------------------
U = 0.15          # m/s, current pinned at the edges (depth-uniform)
NFREQ = 0.0081    # 1/s, buoyancy frequency N at the mean floor
NTOP = 0.0603     # 1/s, N at ZN and above
ZB = 80.0         # m above the mean floor where N starts rising
ZN = 120.0        # m, height over which N rises (it stops rising at ZB + ZN)
H0 = 9.5          # m, amplitude of the bumps
# ------------------------------------------------------------------------------

# Grid (must match param.h)
LLM, MMM, N = 400, 1, 140
DX = 10.0         # m
DEPTH = 280.0     # m, mean depth and depth of the flats
WAVELENGTH = 160.0   # m, of the bumps
NFULL = 6         # full bumps, plus one tapered wavelength at each end
F = 0.0

# Vertical coordinate (must match S-coord in croco.in: theta_s = theta_b = 0)
HC = 1.0e16
RHO0 = 1000.0     # must match croco.in
G = 9.81
SIGMA_TOP = 20.0  # surface density anomaly, arbitrary

RAMP_S = 300.0                   # s, half-cosine ramp of the edge current
BRY_DT, BRY_END = 10.0, 6600.0   # s (covers the 6000 s run)


def nfreq(z):
    """N at height z (m, negative down)."""
    return NFREQ + (NTOP - NFREQ) * np.clip((z + DEPTH - ZB) / ZN, 0.0, 1.0)


_zf = np.linspace(-DEPTH - 2 * H0 - 1.0, 1.0, 20001)
_n2 = nfreq(_zf)**2
_rf = np.concatenate([[0.0], np.cumsum(0.5 * (_n2[1:] + _n2[:-1]) * np.diff(_zf))])   # int_{bottom}^{z} N^2
_rf = SIGMA_TOP + RHO0 / G * (_rf[-1] - _rf)                                              # density, SIGMA_TOP at z = 1 m


def density(z):
    """rho0/g times the integral of N^2 from z to the top; "temp" carries density (lin_EOS_cff = 0 0 0 -1 0)."""
    return np.interp(z, _zf, _rf)


def levels(sc, cs, h):
    """set_depth.F with NEW_S_COORD and zeta = 0."""
    z0 = HC * sc[:, None] + cs[:, None] * h
    return z0 * h * (1.0 / (h + HC))


L, M = LLM + 2, MMM + 2
xl, el = LLM * DX, MMM * DX
x_rho = (np.arange(L) - 0.5) * DX
y_rho = (np.arange(M) - 0.5) * DX
sc_r = (np.arange(1, N + 1) - N - 0.5) / N
sc_w = (np.arange(0, N + 1) - N) / N

# Bumps: sine, centred in the box, with cosine tapers one wavelength long
half_full = 0.5 * NFULL * WAVELENGTH
dist = np.abs(x_rho - 0.5 * xl) - half_full
taper = np.where(dist <= 0, 1.0,
                 np.where(dist < WAVELENGTH, 0.5 * (1 + np.cos(np.pi * dist / WAVELENGTH)), 0.0))
h = DEPTH - H0 * taper * np.sin(2 * np.pi / WAVELENGTH * (x_rho - 0.5 * xl))
z_r = levels(sc_r, -sc_r**2, h)
temp = density(z_r)
dz = np.diff(levels(sc_w, -sc_w**2, h), axis=0)


def add(nc, name, dims, data, units):
    v = nc.createVariable(name, "f8", dims)
    v.units = units
    v[...] = data


with Dataset("croco_grd.nc", "w") as nc:
    for name, size in (("xi_rho", L), ("eta_rho", M), ("xi_u", L - 1),
                       ("eta_v", M - 1), ("one", 1)):
        nc.createDimension(name, size)
    v = nc.createVariable("spherical", "S1", ("one",))
    v[:] = np.array(["F"], dtype="S1")
    add(nc, "xl", ("one",), xl, "meter")
    add(nc, "el", ("one",), el, "meter")
    r2d = ("eta_rho", "xi_rho")
    add(nc, "h", r2d, np.broadcast_to(h, (M, L)), "meter")
    add(nc, "f", r2d, F, "second-1")
    add(nc, "pm", r2d, 1.0 / DX, "meter-1")
    add(nc, "pn", r2d, 1.0 / DX, "meter-1")
    add(nc, "x_rho", r2d, np.broadcast_to(x_rho, (M, L)), "meter")
    add(nc, "y_rho", r2d, np.broadcast_to(y_rho[:, None], (M, L)), "meter")

with Dataset("croco_ini.nc", "w") as nc:
    for name, size in (("xi_rho", L), ("eta_rho", M), ("xi_u", L - 1),
                       ("eta_v", M - 1), ("s_rho", N), ("s_w", N + 1), ("time", None)):
        nc.createDimension(name, size)
    t = nc.createVariable("scrum_time", "f8", ("time",))
    t.units = "second"
    t[0] = 0.0
    r, uu, vv = ("eta_rho", "xi_rho"), ("eta_rho", "xi_u"), ("eta_v", "xi_rho")
    for name, dims, data, units in (
            ("zeta", ("time",) + r, 0.0, "meter"),
            ("ubar", ("time",) + uu, 0.0, "meter second-1"),
            ("vbar", ("time",) + vv, 0.0, "meter second-1"),
            ("u", ("time", "s_rho") + uu, 0.0, "meter second-1"),
            ("v", ("time", "s_rho") + vv, 0.0, "meter second-1"),
            ("temp", ("time", "s_rho") + r, np.repeat(temp[:, None, :], M, axis=1), "kilogram meter-3")):
        var = nc.createVariable(name, "f8", dims)
        var.units = units
        shape = tuple(1 if d == "time" else nc.dimensions[d].size for d in dims)
        var[0] = np.broadcast_to(data, shape[1:]) if np.ndim(data) == 0 else data

with Dataset("croco_bry.nc", "w") as nc:
    tb = np.arange(0.0, BRY_END + BRY_DT, BRY_DT)
    ub = U * 0.5 * (1.0 - np.cos(np.pi * np.clip(tb / RAMP_S, 0.0, 1.0)))
    nt = tb.size
    for name, size in (("xi_rho", L), ("xi_u", L - 1), ("eta_rho", M),
                       ("eta_v", M - 1), ("s_rho", N), ("bry_time", None)):
        nc.createDimension(name, size)
    v = nc.createVariable("bry_time", "f8", ("bry_time",))
    v.units = "day"
    v[:] = tb / 86400.0
    for side, i in (("west", 0), ("east", L - 1)):
        e = ("bry_time", "eta_rho")
        add(nc, f"zeta_{side}", e, np.zeros((nt, M)), "meter")
        add(nc, f"ubar_{side}", e, np.repeat(ub[:, None], M, axis=1), "meter second-1")
        add(nc, f"vbar_{side}", ("bry_time", "eta_v"), np.zeros((nt, M - 1)), "meter second-1")
        add(nc, f"u_{side}", ("bry_time", "s_rho", "eta_rho"),
            np.broadcast_to(ub[:, None, None], (nt, N, M)), "meter second-1")
        add(nc, f"v_{side}", ("bry_time", "s_rho", "eta_v"), np.zeros((nt, N, M - 1)), "meter second-1")
        add(nc, f"temp_{side}", ("bry_time", "s_rho", "eta_rho"),
            np.broadcast_to(temp[:, i][None, :, None], (nt, N, M)), "kilogram meter-3")

K = 2 * np.pi / WAVELENGTH
print(f"{L} x {M} x {N} points, depth {h.min():g} .. {h.max():g} m, dz {dz.min():.3g} .. {dz.max():.3g} m")
zc = -DEPTH + np.arange(1, 280, 2.0)
nc_ = -np.diff(density(zc)) / np.diff(zc) * G / RHO0
print(f"check: N from the density at 1, 59, 119, 179 m above the floor: "
      + ", ".join(f"{np.sqrt(nc_[i]):.5f}" for i in (0, 29, 59, 89)))
print(f"density {temp.min():.3f} .. {temp.max():.3f}   U K = {U * K:.5f}, N = {NFREQ:g}, "
      f"U K / N = {U * K / NFREQ:.3f}, N H0 / U = {NFREQ * H0 / U if U else float('nan'):.3f}, slope K H0 = {K * H0:.3f}")
