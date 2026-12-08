---
name: croco
description: Working with CROCO in this workspace (croco_pod) - setting up, running, checking and plotting configs, tutorials and sims. Use for any CROCO model task here.
---

# CROCO in croco_pod

## The toolbox: alligator

Reusable code for CROCO work lives in the `alligator` Python package at the repo root, not in per-folder scripts:
getting data, building inputs (grid, initial, boundary, forcing), checking runs, plotting and movies.

- Use croco_pytools (`$PYTOOLS_DIR`) where it covers the job; alligator fills the gaps around it and does not
  re-implement it.
- Before writing a script, look in `alligator/` and its `croco-*` commands (`[project.scripts]` in `pyproject.toml`)
  for one that already does it.
- alligator is installed editable into `/opt/venv`, so `import alligator` works anywhere in the container; CLI
  commands are `croco-<tool>`, on PATH.
- A one-off script stays in its run folder. When the same job is needed a second time, propose it for alligator
  ("Tool candidate: ...") instead of copying it.
- New or changed alligator code starts as a spec in `alligator/design/` (process in `alligator/design/README.md`).
  Code is written only after the user approves the spec.
- Scripts already in `sims/` and `building_intuition/` stay where they are: they reproduce past runs.

## Seeding a config

Use `croco-seed DEST --croco-in SUFFIX`, not `create_config.bash`. `jobcomp` copies all source from `$CROCO_SRC`
into `Compile/` and then overlays local `*.F`/`*.h`, so a config needs only `cppdefs.h`, `param.h`, `jobcomp`,
`croco.in`. Keep any other local copy out: it silently overrides the source.

## Before a run

Agree with the user on what gets measured (which numbers, where, at what times) and which figures or movie,
and write that in the folder's NOTES.md. Run only once that is agreed. Afterwards, report each agreed item
first; anything else found comes after, labelled as extra.

## Building a custom model

Build it up one input at a time, from what should matter most to what should matter least, so each step
can be debugged and its effect seen:

- Start from the grid and bathymetry at rest (nothing should move), then add forcing one piece at a time,
  e.g. tide, boundary currents, rivers and T/S (density), atmosphere (wind, heat, pressure), waves, sediment.
- The order depends on the place and the question: propose an order with the reason for it, and let the
  user choose.
- All steps live as subfolders of one folder for the model being built (e.g. `sims/<model>/<nn>_<step>/`).
  Each step is its own run, with outputs agreed before it runs (see "Before a run") and compared against
  the previous step.
- Input data shared by the steps (and by other models of the same area) lives at the repository root in
  `data/<kind>/<region>/`: `bathymetry`, `tides`, `ocean`, later e.g. `atmosphere`, `rivers`. Each folder
  has a NOTES.md (what, from where, how to rebuild) and its download/build scripts; git tracks only
  `.md` and `.py`, everything else is rebuilt by the scripts.

### Guides

Step-by-step guides for the steps above, in `guides/`. Read the one for a step before starting it.

- `guides/bathymetry.md`: the bathymetry product for a region (sources, stitching, datum, spot-check
  figures) and a model grid at one resolution, tested at rest. Built from one case so far.
- `guides/tides.md`: tide atlas data for a region, the tide forcing file, how the tide enters a run,
  dt and numerics, and the checks every tide run gets (sea level vs the atlas, movie with arrows).
  Built from one case so far.
- `guides/ocean_forcing.md`: large-scale currents from an ocean reanalysis (e.g. GLORYS): data for a
  region, initial and boundary files with croco_pytools, run config, and the checks (do the currents
  show up and stay: maps, transports, movie). Built from one case so far.
- `guides/atmosphere.md`: surface wind, heating and freshwater through bulk formulas: the product
  (e.g. HRRR-Alaska via `croco-hrrr-ak`), what CROCO's bulk code reads and its unit traps, the run
  config (`BULK_FLUX`, `BULK_LW`, `READ_PATM`, the `ANA_SMFLUX` trap), and the checks (surface drift vs
  the ocean source, SST vs buoys, flux maps, movie). Built from one case so far.
- `guides/rivers.md`: freshwater point sources: GloFAS discharge with its drainage map, gauges,
  temperature from glacier fraction, `croco-rivers` (placement, channels, carving drying coasts), the
  run config, the checks (per-source freshening, freshwater budget with one reference salinity,
  plumes, coastal current, estuary box budgets) and the figures to show the user. Built from one case
  so far.

## Talking with the user

- Run the simulations and report what was agreed. Don't guess what the user is trying to work out, and
  don't add interpretation they didn't ask for.
- Keep replies to a couple of short paragraphs: what ran, where the figures are, the agreed numbers.
  Offer at most one next step. Questions get short answers so it stays a conversation.

## Lessons learned

Each entry: what we ran, what went wrong, why, how we ended up running it.

### Halving dx needs more than halving dt near a river mouth

- Ran: RIVER with 2-cell (1 km) channels at dx = dy = 500 m (was 1 km), dt 270 s (was 540), NDTFAST 60.
- Went wrong: blew up on day 0.33 (step ~105) at the channel mouth, `STEP2D: ... BLOW UP`, VMAX > 100 m/s.
  The barotropic Courant number (Cu_max in run.log) was unchanged at 0.48 and u dt/dx was ~0.3 in both
  runs, but the vertical Courant number w dt/Hz in the thin surface layers at the mouth was 1.82 (0.75 in
  the 1 km run). The east edge of the box was not the cause (same blow-up with it restored).
- Why: a Courant number above 1 means the water moves more than one cell per time step. The scheme only
  passes information to the neighbouring cell each step, so it can't keep up and errors grow. The outflow
  at the mouth pushes water up through surface layers ~1 m thick, so the vertical number went over 1 first.
- Ran it with: dt 135 s (NTIMES and NWRT doubled); 5 days, `MAIN: DONE`, max w dt/Hz 0.80 in the
  6-hourly history.

### Put river sources at the head of a channel, not on the bare coast

- Ran: RIVER with PSOURCE in long channels (stock), in 2-cell channels, and directly on the coast.
- Went wrong: on the bare coast the plume came out weaker and thicker.
- Why: with the same inflow profile in all three runs, the coast run was still weaker, so it is the channel.
- Ran it with: a short channel (2 cells) carved into the land; it did as well as the long stock channels.

### With USE_CALENDAR, the dates and output_time_steps in croco.in override NTIMES and NWRT

- Ran: ESTUARY as stock, expecting NTIMES 8640 (12 h) and history every NWRT = 100 steps.
- Went wrong: it ran 24 h with hourly history. run.log said "Ntimes from date_start and date_end: 17280".
- Why: with USE_CALENDAR, the run length comes from start_date / end_date, and the history interval from
  output_time_steps DT_HIS (hours): read_inp.F sets nwrt = ceiling(dt_his*3600/dt). NTIMES and NWRT in
  croco.in are ignored.
- Ran it with: set run length and output interval through start_date / end_date and output_time_steps,
  and check the "Ntimes from date_start" line in run.log.

### make_grid.py's smoothing lifts negative depths to +0.15 m

- Ran: croco_pytools make_grid.py for the gulf grid with hmin −5 m, so the Cook Inlet flats could dry
  (WET_DRY).
- Went wrong: after smoothing, every depth below 0 came out as about +0.15 m: the flats would never
  dry. On a toy strip, −3 and −1.5 m both became +0.15 m.
- Why: lsmooth smooths log(h/hmin), which has no meaning for h ≤ 0, so negative depths do not survive it.
- Ran it with: make_grid.py's own pieces, smoothing h + 10 m and taking the 10 m off afterwards
  (sims/gulf/00_grid_rest/build_grid.py): the toy strip kept −1.5, −1.5 m; the gulf grid kept 84 wet
  cells above mean sea level.

### Cap land heights before averaging bathymetry onto a coarse grid

- Ran: the gulf 4 km grid from ~48 m bathymetry that includes land heights (ETOPO).
- Went wrong: Knik Arm and most Prince William Sound fjords came out as land.
- Why: each 4 km cell averages everything inside it. A fjord 1–2 km wide between mountains hundreds of
  metres high averages to land.
- Ran it with: land capped at +20 m before averaging. Knik Arm came back (1 cell wide) and the
  fjords stayed water.

### auxiliary_history_fields: the flag order is read_inp.F's, not the header's

- Ran: gulf 00a with flags set under the stock croco.in header line.
- Went wrong: the history file got different fields from the ones intended.
- Why: the header line in croco.in does not match the order read_inp.F reads the flags in.
- Ran it with: the order from read_inp.F (rho Omega W Akv Akt Aks bvf Visc3d Diff3d HBL HBBL Bostr
  Bustr Bvstr Wstr …), written into our croco.in header so it stays right.

### CROCO history files: _FillValue = 0, dry cells ±999

- Ran: reading gulf 00a/00b history with netCDF4/xarray defaults.
- Went wrong: real zeros (e.g. zeta and velocities at rest) came back masked.
- Why: the history variables carry _FillValue = 0, so the reader treats every exact 0 as missing.
  Dry cells are written as ±999.
- Ran it with: reading unmasked (netCDF4 set_auto_mask(False), xarray mask_and_scale=False) and
  masking with mask_rho and the ±999 dry values by hand.

### make_tides.py: run it from prepro, check the log, match the grid's longitudes

- Ran: croco_pytools `make_tides.py` on a regional FES crop (gulf, 156–144W).
- Went wrong: the first run, from the config folder, couldn't find `./Modules/tides.txt`. The second
  stopped with an `ERROR` on longitudes but exited 0, with no file written.
- Why: it reads `Modules/tides.txt` relative to the working directory. On an error it ends with a bare
  `sys.exit()`, which returns 0. It only wraps longitudes for global data (`tides_tools.py` 638–672),
  and the crop was in 0–360 while the grid is in −180–180.
- Ran it with: `cd $PYTOOLS_DIR/prepro && python make_tides.py <abs path>/tides.ini`, input longitudes
  in the grid's convention (`croco-aviso-tides` now writes them that way), then checked the log for
  `ERROR` and that the file exists.

### Strong tidal currents in a deep channel next to flats can need a smaller dt

- Ran: gulf 4 km grid with FES tides, dt 240 s, NDTFAST 40, stock `M2FILTER_NONE`.
- Went wrong: it blew up at hour 29 with `STEP2D ... BLOW UP`. It was always in the same place: a trough
  25–45 m deep beside the Cook Inlet flats, with tidal currents around 3 m/s. Sea level there flipped
  sign every step (a 2·dt oscillation) and grew about 15 % per step. Turning on `M2FILTER_POWER` only
  delayed it, to hour 47.6.
- Why: it's a numerical mode, not physics. The horizontal Courant number was about 0.2 + 0.2 in x and
  y, under the WENO5 limit of about 0.89, but that was apparently not enough with the trough's steep
  gradients. The vertical Courant number there stayed ≤ 0.1. We did not isolate which term is
  responsible.
- Ran it with: dt 120 s and the stock filter. It ran 10 days to `MAIN: DONE` twice (barotropic, then
  stratified). With and without `M2FILTER_POWER`, sea level agreed to about 1 cm.

### Ocean data for make_ini/make_bry must reach ~0.5° past the grid

- Ran: croco_pytools `make_ini.py` / `make_bry.py` on daily GLORYS12 cropped to the gulf grid + 0.2°.
- Went wrong: both finished without an error. The initial file had NaN on the grid's whole outer ring
  (all 442 wet cells on the open edges). In the boundary file, zeta, ubar, vbar, T and S were all NaN,
  and u, v were a constant 0.5.
- Why: pytools cuts the input to the grid plus 6 × max(source, grid spacing) (`input_class.py`,
  `_compute_buffer_bounds`), about 0.5° here, and interpolates with the points around each cell. Its
  only check is that the data cover the grid, so a smaller margin leaves the edges without data and
  no warning.
- Ran it with: GLORYS cropped to the grid + 1° (pytools' own download default), then checked both
  files for NaN or fill on every wet cell and open edge (`make_inputs.py`). The files came out clean
  and 02a ran 31 days.

### With WENO5 advection, DIAGNOSTICS_TS's hmix is not the numerical diffusion

- Ran: gulf 04a_diag, `TS_HADV_WENO5`, `TS_DIF2` with `tnu2 = 0`, `SPONGE`, `DIAGNOSTICS_TS`, to
  measure how much horizontal mixing the model does in Cook Inlet.
- Went wrong: `salt_hmix` was zero everywhere except the sponge band at the open edges, though WENO5's
  numerical diffusion is active everywhere.
- Why: `step3d_t.F` stores only the centred (C6) part of horizontal advection in `TXadv/TYadv` and puts
  the rest (WENO5 − C6, the numerical diffusion) into `THmix`. `t3dmix_S.F`, called because `TS_DIF2`
  is on, then *assigns* `THmix` its explicit mixing, overwriting it. All terms are divided by the same
  instantaneous cell volume.
- Ran it with: numerical diffusion = `rate` − (`xadv` + `yadv` + `vadv` + `hmix` + `vmix` + `forc`),
  exact cell by cell. Volume integrals of daily-averaged terms still carry the tide's covariance of
  volume and term, so compare terms, don't read box totals as fluxes.

### End the run at least one bulk record before the bulk file's last

- Ran: gulf 04a month, `BULK_FLUX`, `end_date` 2022-09-01 00:00 = the last record of the HRRR bulk file.
- Went wrong: it stopped 2 steps before the end with `GET_BULK - ERROR: requested time record 749
  exceeds the last available`, without `MAIN: DONE`. The last daily average, written at the end, was
  lost.
- Ran it with: not rerun (the hourly output was complete). For the next runs: `end_date` at least one
  bulk record (1 h for HRRR) before the bulk file's last, or a bulk file reaching past `end_date`.

### Centred tracer advection drives salinity below 0 at river mouths

- Ran: gulf 04d, 04a with `TS_HADV_WENO5` replaced by `TS_HADV_RSUP3` (CROCO's recommendation for
  realistic runs), 128 river sources at salinity 0, wet/dry flats.
- Went wrong: from hour ~46 the surface salinity went negative at river mouths (Susitna −1.4 to −1.6,
  Copper delta −0.5 to −0.75). At hour 51 it blew up on drying flats next to the Turnagain-mouth
  sources (S 259, T 124 °C, then NaN).
- Why: RSUP3's advection is centred 4th order (`TS_HADV_C4`), and its face values undershoot next to a
  sharp front. For cells 0, 0, 0 | 20 the face between two river cells gets
  [7·(0 + 0) − (0 + 20)]/12 = −1.67. River water at 0 then goes below 0. RSUP3's hyperdiffusion didn't
  keep up. Not determined: whether the undershoots or the isopycnal rotation on the near-zero-thickness
  flat cells set off the blow-up.
- Ran it with: back to `TS_HADV_WENO5`, which undershoots far less but is not free of it (see the next
  lesson). Any scheme with centred tracer advection (`TS_HADV_C4`, `TS_HADV_RSUP3`, …) is out wherever point
  sources bring salinity-0 water.

### Spread a big river over several faces: WENO5 also goes below 0 at a single-face mouth

- Ran: gulf_2km 04a, `TS_HADV_WENO5`, the Susitna (2,541 m³/s, salinity 0) through one face into a carved
  channel on the Susitna Flats.
- Went wrong: the hourly surface salinity went below 0 in 17 cells next to the channel, in 61 of 72 hours,
  down to −4.15. Daily means went down to −0.30. The 4 km 04a had the same thing, smaller (−0.87 in one
  cell), and nobody noticed it.
- Why: WENO5 is not positivity-preserving. A large flow through one face keeps a sharp front of salinity-0
  water against tidal flats that keep wetting and drying, and the scheme undershoots there. Not determined:
  how much comes from the wet/dry cells themselves.
- Ran it with: the Susitna as a delta over 7 coastal cells (363 m³/s each, croco-rivers `delta` override).
  04b, 3 days: surface minimum 0.00 and daily means ≥ 0.05. After any river run, check the salinity minimum
  in the surface file, leaving out the −999 dry cells.

### Don't judge a tidal estuary against a reference without tidal mixing

- Ran: gulf 04a (4 km, FES tides, rivers), Cook Inlet surface salinity compared with GLORYS12 for a
  month.
- Went wrong: the model looked ~4 too salty in mid Cook Inlet, and we spent several runs (more
  diffusivity, moved outlets, other advection) chasing that difference.
- Why: GLORYS's Cook Inlet is strongly stratified, the model's is mixed top to bottom. Days 11–30
  surface → bottom salinity at the Forelands: GLORYS 22.5 → 29.7, model 25.9 → 25.9. So GLORYS's
  fresher surface comes from a fresh layer riding on salt water, which strong tidal mixing does not
  allow. GLORYS12 is, as far as we know (not verified), run without tides; it is also coarser (1/12°)
  and shallower there (18 m vs 30 m at the Forelands).
- Ran it with: in tidally mixed areas, compare against observations (CTD casts, moorings) or a tidal
  model, not a tideless reanalysis. Check the vertical structure (surface vs bottom salinity) of any
  reference before using its surface values as a target.

### pytools' uv_conserv divides by h: huge currents where h ≈ 0

- Ran: croco_pytools `make_ini.py` / `make_bry.py` with `uv_conserv = 1` on the gulf 2 km grid (h down to
  −5 m for wet/dry), then croco-rivers carving drying coasts.
- Went wrong: the initial file had depth-uniform 3D currents up to 27.4 m/s on a few flat cells (ubar there
  −0.18 m/s). Harmless while those cells were dry (03a ran); after the carve made them 2–4 m deep, the run
  blew up at step 0 (`STEP2D: BLOW UP`, VMAX 866,733 m/s). The pytools checks and logs said nothing.
- Why: `ibc_tools.py` `get_uv` corrects u by `- vintegr(u, z_w, ...) / h + ubar_ogcm`: the column
  integral covers h + zeta of water but is divided by h. Where h ≈ 0 that multiplies the mean by
  (h + zeta)/h (−295 at h −0.0008, zeta 0.24).
- Ran it with: after pytools, u ← u − <u> + ubar and v ← v − <v> + vbar on every column of the initial and
  boundary files, <.> the true depth-mean (with NEW_S_COORD each layer's share of the column is
  Δ[(hc·sc_w + h·Cs_w)/(hc + h)], which sums to 1, so no division by depth). Max |u| 27.4 → 0.76 m/s;
  boundaries changed ≤ 0.014 m/s; 04a ran 3 days. Check max |u|, |v| of any pytools initial file.

## How this skill grows

Entries are added only with the user's approval of the exact wording. Each must be reusable beyond one case,
earned (cost time, docs wrong or silent, or specific to this container) and verified by a run; workflow entries
must have worked at least twice. Per-run facts go in that folder's NOTES.md instead.
