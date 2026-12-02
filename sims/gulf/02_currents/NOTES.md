# 02 large-scale currents

Third step of the gulf model: the large-scale circulation (Alaska Current, Alaskan Stream) from daily
GLORYS12, in the initial state and at the open edges, on the 01 setup. Agreed with the user 2026-12-02.

## Setup

- Data: `data/ocean/gulf_of_alaska/raw/glorys/glorys12_daily_2022-07-31_2022-09-01.nc` (repo root):
  daily means of T, S, u, v, zeta, model box + 1° (see NOTES.md there).
- `ibc.ini` + `make_inputs.py` → `croco_ini_mercator_Y2022M08.nc` (2022-08-01 record) and
  `croco_bry_mercator_.nc` (33 daily records, 07-31 to 09-01) with croco_pytools `make_ini.py` /
  `make_bry.py` (reader `mercator`). `make_inputs.py` shifts the boundary times by +12 h and stops on
  any NaN or fill value on a wet cell or open edge.
- Grid: `croco_grd.nc` (symlink to `../00_grid_rest`; pytools reads the grid from the folder it writes to).
- Daily-mean time stamps: GLORYS stamps each daily mean 00:00 of its day. Placed at 12:00 (inferred:
  NCAR's copy of the GLORYS12 daily files gives that day's 12:00 as time coverage; no Copernicus
  document found that says it for this dataset). The initial state uses the 08-01 mean at 08-01 00:00
  (12 h early; accepted).

## Decisions (user, 2026-12-02)

1. Two runs, as in 01: **02a** currents only (no tides), compared with GLORYS; **02b** currents + tides.
2. `M3_FRC_BRY` on (stock COASTAL: off): GLORYS's 3D u, v at the open edges, so the slope current
   comes in with its vertical shear. (M2 = depth-mean flow, M3 = flow at each level; w is never
   prescribed: CROCO computes it from continuity.)
3. `SPONGE` on (stock): damps the mismatch between GLORYS and our 4 km bathymetry at the edges.
   Stock width and viscosity (`XXX` in croco.in), stock boundary nudging (inflow T 1 d, momentum 3 d).
4. Output: history hourly zeta, ubar, vbar (+ Omega); surface file hourly (T, S, zeta, u, v);
   averages daily (zeta, ubar, vbar, u, v, T, S), centred on noon like GLORYS's daily means.

02a config = 01b (dt 120, `M2FILTER_NONE`, `VADV_ADAPT_IMP`, 2 ranks) with: `TIDES` off,
`SPONGE` on, `M3_FRC_BRY` on, `AVERAGES` and `OUTPUTS_SURFACE` on; marked `gulf 02a` in cppdefs.h.
2-day test first, then 10 days (2022-08-01 → 08-11).

## Outputs (02a)

Headline (user: "whether the currents show up"):
1. Surface current maps, model vs GLORYS, days 1, 5, 10 (daily means).
2. Transport through sections across the slope, model vs GLORYS, daily.
3. Movie: surface temperature and surface speed with arrows, hourly.

For diagnosing, reported only if something looks off: `MAIN: DONE`, s/step; domain-mean kinetic
energy and max |u| per hour (adjustment from GLORYS to our bathymetry); domain-mean zeta drift; rms
T and S vs GLORYS at the surface and 200 m; max |ubar| in a 10-cell band per open edge; max vertical
Courant number.

02b adds the two outputs every tide run gets (sea level vs FES with a 25 h mean removed, sea level +
current-arrows movie) and NOAA gauges vs 01b (GLORYS zeta is not relative to MSL: remove the mean).

## Log

- 2026-12-02: first GLORYS crop (model box + 0.2°) gave an initial file with NaN on the grid's outer
  ring (442 wet cells: every wet cell on the S/W/E edges) and a boundary file with all zeta, ubar,
  vbar, T, S NaN and u, v a constant 0.5. pytools pads the grid by 6 × max(source, grid spacing)
  (~0.5° here, `input_class.py` `_compute_buffer_bounds`) and only checks that the data cover the
  grid. Re-downloaded with 1° (pytools' own download default).
- 2026-12-02: with the 1° crop `make_inputs.py` passes: no NaN/fill on wet cells or open edges,
  33 boundary records at noon (44771.5–44803.5 days since 1900). Initial T 1.07–19.67 °C, S
  14.43–34.69 (low S = GLORYS coastal surface freshwater), |u| ≤ 0.53 m/s. Max depth-mean speed at
  the edges: west 0.19, south 0.08, east 0.37 m/s. So the 0.2° crop was the cause.
- 2026-12-02: 2-day test (`02a_currents/test2d/`): `MAIN: DONE`, 910 s, 0.632 s/step. Daily-mean
  surface currents match GLORYS on both days (Alaskan Stream path and speed, Kenai shelf flow, eddy at
  58N 145W). Slope transports model/GLORYS (Sv) day 1, 2: 145.5W −2.35/−1.75, −4.39/−1.91 (narrow
  strip 59.2–59.5N, near the coast); 148W −12.90/−13.28, −13.81/−13.09; 152.5W −2.67/−3.07,
  −2.39/−3.00. Depth-mean KE +22 % in 2 days, still rising. Small fast spot at the east edge
  (56N 144.3W) on day 2. Upper Cook Inlet: GLORYS covers 197 of 329 wet cells (rest extrapolated by
  pytools); flow there grew from median 0.03 to 0.07 m/s (no tide, wind or rivers): adjustment.
- 2026-12-02 01:44 UTC: overnight (user OK): `overnight.sh` runs 02a for 31 days (08-01 → 09-01),
  then 02b (02a + `TIDES`, 10 days), each with its analysis (02b also 01a's analyze.py,
  noaa_compare.py, movie_arrows.py; FES comparison not yet with the 25 h mean removed).

## Results (overnight 2026-12-02)

### 02a: currents only, 31 days (`02a_currents/`, `analysis_currents.txt`)

`MAIN: DONE`, 14024 s, 0.628 s/step. Restart every 10 days (`croco_rst.nc`).
- Maps (`currents_maps.png`, days 1, 5, 10, 20, 31): the Alaskan Stream along the slope (58N 148W →
  55N 156W) stays all month, stronger and straighter than GLORYS's, which weakens and meanders by days
  20–31. The eddy at ~58N 145W survives and drifts slowly west in both. Kenai shelf flow in both.
- Slope transports (`transport.png`): 145.5W and 152.5W follow GLORYS's changes (both peak around
  08-17/18; 145.5W −6.79 vs −6.65 Sv), mostly within ~1 Sv after the first ~10 days (152.5W ends
  1.3 Sv strong). 148W overshoots to −17 Sv by day 5 (GLORYS −12.5) and stays 2–4 Sv stronger all
  month (end −10.6 vs −6.2).
- East-edge eddy at ~56N 144.3W from day 2 to day 31, not in GLORYS (`east_edge_eddy.png`): a
  ring locked to a seamount (h 831 m in ~3900 m water, 5 cells from the east edge, rx0 0.202),
  ~0.4 m/s and nearly depth-uniform. The seamount already had 0.069 m/s at rest in 00b (1 day) and
  0.16 m/s in 01b: sigma pressure-gradient error, possibly grown by the GLORYS currents and the edge
  (not separated). **Accepted (user, 2026-12-02): far from the area of interest; stayed locked all
  month.** Relevant again for lee waves over steep topography: run an at-rest test there first.
- Depth-mean KE: peak 2.84e-3 m²/s² at hour 401 (2.3× start), end 2.19e-3 (no runaway). Max vertical
  Courant 0.15. 25 h mean zeta −0.049 → −0.041 m. Edge bands max |ubar|: W 0.29, E 0.37, S 0.15 m/s.
- Drift vs GLORYS (no surface fluxes yet): surface rms T 0.04 → ~1.0 °C, S 0.11 → ~0.7 by day 31;
  200 m: T 0.07 → 0.23 °C, S 0.016 → 0.059.

### 02b: currents + tides, 10 days (`02b_currents_tides/`)

`MAIN: DONE`, 4459 s, 0.619 s/step. Currents: `analysis_currents.txt` (transports like 02a's first 10
days, 148W slightly stronger). Tides (01a's scripts): `analysis.txt`, `noaa_compare.txt`,
`tide_movie_arrows.mp4`.
- vs FES: open coast std ratio 0.98–1.03, lag 0, corr 0.998–1.000 (as 01b). Max vertical Courant 5.46
  (flats, as 01b).
- vs NOAA: after removing the mean model − gauge difference, rms is as in 01b (Seward 0.10, Kodiak
  0.08 → 0.07, Valdez 0.18 m). The mean difference is ~0.15 m larger than in 01b at the coast
  (Seldovia +0.18 → +0.33, Seward +0.18 → +0.34, Cordova +0.06 → +0.21, Valdez +0.26 → +0.41 m):
  the currents raise mean coastal sea level (likely the set-up that balances the coastal current;
  not checked). `noaa_compare.py` does not remove the mean yet.
- 25 h mean zeta −0.104 → −0.012 m (01b: −0.055 → +0.026).
