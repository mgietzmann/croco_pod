#!/usr/bin/env python
"""Write croco_grd.nc, croco_ini.nc and croco_bry.nc for one building_intuition sim.

Wavy bottom, uniform stratification, pinned current through open west/east edges.
Q4 (sim a): the current falls linearly with height, U (1 - zab / ZC) for zab = height above the mean floor,
and is 0 above ZC. No ramp: the same profile is in the interior from t = 0 and at the edges throughout.
LLM, MMM and N must match param.h. The sim-specific numbers are at the top.

    python make_inputs.py
"""
import numpy as np
from netCDF4 import Dataset

# --- this sim -----------------------------------------------------------------
U = 0.25          # m/s, current at the mean floor
ZC = 140.0         # m above the mean floor where the current reaches 0 (still water above)
NFREQ = 0.02      # 1/s, buoyancy frequency N
H0 = 2.5          # m, amplitude of the bumps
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

BRY_DT, BRY_END = 10.0, 6600.0   # s


def density(z):
    """Linear profile; "temp" carries density (lin_EOS_cff = 0 0 0 -1 0)."""
    return SIGMA_TOP - RHO0 * NFREQ**2 / G * z


def current(z):
    """Current at height z (m, negative down); the floor value U at z = -DEPTH."""
    return U * np.clip(1.0 - (z + DEPTH) / ZC, 0.0, None)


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
h_u = 0.5 * (h[1:] + h[:-1])
z_u = levels(sc_r, -sc_r**2, h_u)
dz_u = np.diff(levels(sc_w, -sc_w**2, h_u), axis=0)
u0 = current(z_u)                                   # (N, L-1)
ubar0 = (u0 * dz_u).sum(axis=0) / dz_u.sum(axis=0)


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
            ("ubar", ("time",) + uu, np.repeat(ubar0[None, :], M, axis=0), "meter second-1"),
            ("vbar", ("time",) + vv, 0.0, "meter second-1"),
            ("u", ("time", "s_rho") + uu, np.repeat(u0[:, None, :], M, axis=1), "meter second-1"),
            ("v", ("time", "s_rho") + vv, 0.0, "meter second-1"),
            ("temp", ("time", "s_rho") + r, np.repeat(temp[:, None, :], M, axis=1), "kilogram meter-3")):
        var = nc.createVariable(name, "f8", dims)
        var.units = units
        shape = tuple(1 if d == "time" else nc.dimensions[d].size for d in dims)
        var[0] = np.broadcast_to(data, shape[1:]) if np.ndim(data) == 0 else data

with Dataset("croco_bry.nc", "w") as nc:
    tb = np.arange(0.0, BRY_END + BRY_DT, BRY_DT)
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
        j = 0 if side == "west" else L - 2               # edge u point
        add(nc, f"ubar_{side}", e, np.full((nt, M), ubar0[j]), "meter second-1")
        add(nc, f"vbar_{side}", ("bry_time", "eta_v"), np.zeros((nt, M - 1)), "meter second-1")
        add(nc, f"u_{side}", ("bry_time", "s_rho", "eta_rho"),
            np.broadcast_to(u0[:, j][None, :, None], (nt, N, M)), "meter second-1")
        add(nc, f"v_{side}", ("bry_time", "s_rho", "eta_v"), np.zeros((nt, N, M - 1)), "meter second-1")
        add(nc, f"temp_{side}", ("bry_time", "s_rho", "eta_rho"),
            np.broadcast_to(temp[:, i][None, :, None], (nt, N, M)), "kilogram meter-3")

K = 2 * np.pi / WAVELENGTH
print(f"{L} x {M} x {N} points, depth {h.min():g} .. {h.max():g} m, dz {dz.min():.3g} .. {dz.max():.3g} m")
print(f"current at the edge u point {u0[:, 0].min():.4f} .. {u0[:, 0].max():.4f}, depth mean {ubar0[0]:.4f}; "
      f"Richardson number N^2 / (dU/dz)^2 = {(NFREQ * ZC / U)**2:.0f}")
print(f"density {temp.min():.3f} .. {temp.max():.3f}   U K = {U * K:.5f}, N = {NFREQ:g}, "
      f"U K / N = {U * K / NFREQ:.3f}, N H0 / U = {NFREQ * H0 / U if U else float('nan'):.3f}, slope K H0 = {K * H0:.3f}")
