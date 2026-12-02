# 00 grid + bathymetry at rest

First step of the gulf model: the grid and bathymetry with nothing forcing it. The water should not
move. Whatever does move is an error of the grid or numerics (mostly the pressure-gradient error of
sigma coordinates over steep slopes), and it sets the noise floor for every later step.

Bathymetry: `data/bathymetry/gulf_of_alaska/bathy.nc` at the repo root (MSL, ~48 m; see `NOTES.md` there). Case key: COASTAL.

## Decided (2026-11-30)

- **Box: 156–144W, 54.0–61.7N, plain lon/lat (no rotation).** The south edge keeps ≥ ~0.6° of
  water deeper than 4000 m all along the coast (4000 m is reached at 54.61N at 156W, 59.24N at 144W).
  The north edge clears Knik Arm's head. The bathymetry is stitched for this box + 0.2°.
  (A rotated 800 × 380 km box was tried first: its south-east edge clipped the slope south of western
  Kodiak, and its corners left the stitched area.)
- **Bristol Bay and any other water not connected to the gulf: land.**
- **Horizontal: 4 km to start** (to get things working); finer later.
- **Vertical: 40 sigma levels, `theta_s` 7, `theta_b` 2, `hc` 200 m** (NEW_S_COORD). At 500 m depth:
  3.6 m top layer, 4.7 m at 50 m, 21 levels in the top 100 m. At 5 m depth the top layer is 0.12 m:
  watch the vertical Courant number once tides are in.

Vertical Courant number: log its max (and where) in every run. In sigma coordinates it goes roughly
as N × dt × horizontal convergence, about independent of depth, so it spikes at fronts, mouths and
steep slopes, not just in shallow water. If it limits dt (likely once tides flood the Cook Inlet
flats): `VADV_ADAPT_IMP` (adaptive implicit vertical advection, Shchepetkin 2015; listed as `#undef`
in the COASTAL block) as its own step. It forces splines vertical advection for momentum and tracers.

## Still to decide

- `hmin`: the default 50 m would erase Cook Inlet's mudflats. With WET_DRY, h has to go negative (the
  MHW shoreline near Anchorage is at +4.05 m above MSL in our bathymetry).
- `hmax`: none (~5.5–6 km in the box) or a cap. A cap is a physical change: the user's call.
- `rfact` (max slope factor rx0, default 0.2): default to start; rx0/rx1 maps come with the grid.
- Land mask: **no shapefile needed.** With `hmin` ≤ 0, `make_grid.py` never opens it
  (`grid_tools.py` `GetMask.mask`, lines 458 and 546–550): every cell starts as water and becomes land
  where depth `hraw` ≤ `hmin`. So the coastline is the `hmin` contour of our bathymetry (e.g. `hmin`
  = −5 m: anything lower than 5 m above MSL is ocean that may sit dry). Low ETOPO land (Susitna, Copper
  River deltas) would join as flats: check in the mask map. `mask_isolated_waterbodies` (single_connect)
  then turns Bristol Bay and any disconnected lake into land.
- Not checked yet: whether the smoothing routine (`lsmooth`) handles negative `hmin`. (CROCO itself
  takes negative h: the Vilaine tutorial grid went to −2.5 m.)

## Grid built (2026-11-30): `build_grid.py` + `grid.ini` → `croco_grd.nc`; `plot_grid.py` → figures

- Why not `make_grid.py` as is: its log-smoothing (`lsmooth`, on log(h/hmin)) lifts h < 0 to
  ~+0.15 m, silently erasing the mudflats (tested on a toy strip: −3, −1.5 m → +0.15, +0.15 m).
  `build_grid.py` uses its pieces but smooths h + 10 m and takes the 10 m off (toy: → −1.5, −1.5 m).
- Land is capped at +20 m before averaging (v1 without it: Knik Arm and most PWS fjords came out as
  land, averaged with the mountains). v1 kept in `v1_no_land_cap/`.
- Result: 174 × 214 cells, dx 3.64–4.51 km, dy 4.00 km; 28,357 wet (75 %), all face-connected;
  h −4.73 to 5730 m; 84 wet cells above MSL, 255 shallower than 5 m. Knik Arm is in (1 cell wide);
  **Turnagain Arm is not** (needs a finer grid).
- Cost of the shift: rx0 is a ratio, |h1 − h2| / (h1 + h2); the shift adds 20 m below the line, so
  the 0.2 limit is looser where h is comparable to 10 m. Real rx0 p99: 0.96 (0–10 m), 0.45 (10–50),
  0.24 (50–200), 0.21 (200–1000) vs 0.20 on the shifted depths. Haney rx1 p99 overall 31; mostly
  shallow cells. Left as is until 00b shows what it does to currents at rest.

## Runs (once the above is decided)

- **00a**: uniform T and S, at rest, 2 days, closed boundaries. Expect max |u| at round-off level.
  Also measures s/step.
- **00b**: same, with a horizontally uniform T/S profile (stratified), at rest, 2–5 days. Any current
  is pressure-gradient error. Shows where (slope, trench, fjords) and how big.

## 00a setup (`00a_uniform/`, seeded with `croco-seed --croco-in Coastal`)

- `cppdefs.h`: COASTAL on, REGIONAL off. In the COASTAL block, off: VILAINE (own grid), TIDES,
  OBC_WEST/SOUTH (closed box), MUSTANG, SPONGE, BULK_FLUX, FRC_BRY, PSOURCE(_NCFILE). On: MPI,
  ANA_SSFLUX, ANA_SMFLUX, ANA_SRFLUX (zero fluxes). Everything else stock COASTAL: WET_DRY,
  NEW_S_COORD, GLS_MIXING, WENO5 advection, UV_VIS2 + Smagorinsky, TS_DIF2, NONLIN_EOS,
  ANA_INITIAL (default branch: T = 20 °C, S = 35 everywhere, at rest). Each changed line is marked
  `gulf 00a` with its stock value.
- `param.h`: LLm0 174, MMm0 214, N 40; NP_XI 1 × NP_ETA 2.
- `croco.in`: dt 240 s, NDTFAST 40 (6 s fast step; ~237 m/s waves at 5730 m, 4–4.5 km cells →
  barotropic Courant ≈ 0.47), 2000-01-01 to 01-03 (2 days, 720 steps), history hourly, sigma
  7 / 2 / 200 m, grid `../croco_grd.nc`. History adds W and Wstr (to check the wind stress is zero).
- At start-up `set_depth.F` (lines 88–89) lifts zeta on cells above MSL to Dcrit − h: they start
  dry.

## 00a results

- Fixes on the way: `NC4PAR` off (apt netCDF: `nc-config --has-parallel4` = no); NRREC 0 in
  `croco.in` (with ANA_INITIAL the analytic start is used only if NRREC = 0). Auxiliary history flag
  order is read_inp.F's (rho Omega W Akv Akt Aks bvf Visc3d Diff3d HBL HBBL Bostr Bustr Bvstr Wstr …),
  not the stock croco.in header. The history file has `_FillValue = 0`: read it unmasked. Dry cells
  are ±999.
- 2 h run (12-min output): max |u| grew steadily, 0.5 → 4.9 mm/s, at the bottom level over the
  seamounts and lower slope (2.4–4.2 km). Near dry cells ≤ 0.07 mm/s. Likely the leftover
  compressibility term of NONLIN_EOS (rho = rho1 + qp1 |z|) meeting sigma-coordinate pressure-gradient
  error on steep slopes; not proven (linear-EOS test skipped: user judged mm/s irrelevant for now).
- 1 day run (hourly): `MAIN: DONE`, 241 s wall on 2 ranks (0.67 s/step incl. start-up).
  max |u| 2.5 → 10.4 mm/s by 7 h, dips to 7.7 at 13 h, back up to 11.7 mm/s at 23–24 h (dip about an
  inertial period: 14.4 h at 56N). max |ubar| grows steadily to 5.4 mm/s at 24 h, not levelling.
  Where: seamounts (54.5N 147.3W, 56.3N 145.3W, …) and the slope foot; the shelf stays still.
  max |zeta change| 1.3e-4 m; max vertical Courant 3.1e-3; wind stress exactly 0.
  Figures: `00a_uniform/analysis_timeseries.png`, `analysis_map.png`; numbers `analysis.txt`.

## 00b setup and results (`00b_stratified/`)

- Start: one horizontally uniform T/S profile at rest, so any current is model error. Profile:
  GLORYS12 monthly mean 2022-08 (`data/ocean/gulf_of_alaska/fetch_glorys.py` at the repo root, dataset
  `cmems_mod_glo_phy_my_0.083deg_P1M-m`), area average (cos lat weighted) over all water in the box
  (`make_profile.py` → `profile_2022-08.csv/.png`): 12.9 °C / 31.44 at the surface, thermocline
  15–50 m, 3.0 °C at 900 m, 1.15 °C at 4000 m; S to 34.68. Data to 5275 m, held constant below.
  `make_ini.py` puts it on every column's sigma levels → `croco_ini.nc`.
- Config: 00a with ANA_INITIAL off, NRREC 1 / `croco_ini.nc`, dates 2022-08-01 to 08-02 (a first
  run labelled 2000-01-01 gave identical numbers; nothing here depends on the date).
- 1 day: `MAIN: DONE`, 242 s. max |u| by depth band at 24 h (peak): shelf < 200 m 69 (73) mm/s,
  slope 200–3000 m 133 (135) mm/s, deep > 3000 m 46 (46) mm/s; still creeping up on the slope.
  Overall max |u| 0.135 m/s at 56.18N 152.86W; max |ubar| 0.037 m/s; max |zeta change| 5.5 mm;
  max vertical Courant 0.045 (h 399 m).
  Where: a band along the 200–1000 m contours all along the shelf break, rings at the seamounts,
  speckle in the PWS fjords and Kodiak bays; mid-shelf, Cook Inlet and abyssal plain quiet. Classic
  sigma pressure-gradient error (steep slopes × stratification); the real-ocean response to a flat
  stratification (mixing at a sloping bottom) would be mm/s.
- User's call (2026-11-30): acceptable for now, not a blocker. Levers if it matters later: smaller
  `rfact`, other stretching.
- Figures: `analysis_regions.png`, `analysis_map.png`, `analysis_timeseries.png`,
  `surface_speed.mp4`; numbers `analysis.txt`.

## Outputs (proposal, to agree before 00a)

1. Grid figures: h, mask, rx0 and rx1 maps, and h_raw − h (what smoothing removed).
2. 00a: max |u| and max |zeta| vs time, and where the max is; max vertical Courant number
   (|w| dt / Hz) and where; wind stress max (should be 0); `MAIN: DONE`; s/step and wall time.
3. 00b: max |u| vs time (whole domain and per region), map of max |u| at the end, movie of
   surface speed.
