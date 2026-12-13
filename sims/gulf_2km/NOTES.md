# gulf_2km: the gulf model at ~2 km

The gulf stack (`sims/gulf`, 4 km, steps 00–04) rebuilt at half the grid spacing. Goal (user, 2026-12-04,
built autonomously while they were away): a stable 3-day run of the full stack (tides + GLORYS currents +
HRRR-Alaska atmosphere + rivers), with the same physics and keys as gulf 04a. No new physics choices here:
tracer settings exactly 04a's (WENO5, `TS_DIF2` with TNU2 = 0, `TS_MIX_S`; no Smagorinsky, no TNU2 > 0, no
RSUP3). Folder layout mirrors `sims/gulf`, so the relative paths in the configs are unchanged.

## 00 grid (`00_grid_rest/`)

- `grid.ini` = the 4 km one with `dlon` 0.069 → 0.0345, `dlat` 0.036 → 0.018. Same `build_grid.py`
  (LAND_CAP 20 m, shift-smoothing), hmin −5, rfact 0.2, interp_rad 2 (cells, so 2× finer averaging).
- Result (`grid_report.txt`): 348 × 428 cells, dx 1.82–2.25 km, dy 2.00 km; 111,359 wet (74 %);
  h −5.00 to 5763.5 m; 467 wet cells above MSL, 1,207 shallower than 5 m. rx0 p99 0.41, rx1 p99 28.
- Turnagain Arm is now in the grid (`grid_upper_cook_inlet.png`); Knik Arm is 2–3 cells wide.
- No at-rest (00a/00b) runs at 2 km: skipped to save time; the 4 km at-rest results set expectations.

## 01 tides (`01_tides/`)

`tides.ini` as 4 km (paths to this folder). `make_tides.py`: no errors in the log, no NaN on wet cells.

## 02 initial + boundary (`02_currents/`)

`ibc.ini` + `make_inputs.py` as 4 km (+12 h shift on the boundary times): all checks passed.
- Spurious initial currents: 6 columns with |u| or |v| 1.1–3.5 m/s, uniform with depth, all on cells
  with h −0.0 to 5 m (60.29N 145.19W Copper flats; 60.94N 150.07W Turnagain Arm; 56.94N 153.88W;
  59.89N 152.74W). Likely pytools' `uv_conserv` correction divided by a near-zero depth. At 4 km the
  max was 0.53 m/s. Left as is for now (cells start dry: set_depth lifts zeta to Dcrit − h); revisit
  if a run fails there.

## 03 atmosphere (`03_atmosphere/`)

`croco-hrrr-ak` on the 2 km grid, same period as 4 km (2022-07-31T21 → 09-01T00), from the cache.

## Runs

### 03a (`03_atmosphere/03a_atmosphere/`): no rivers, 3 days, dt 60 s, NDTFAST 40, 6 ranks

= gulf 03a config (cppdefs unchanged; param.h LLm0 348, MMm0 428, NP 1 × 6) with dt 120 → 60 s,
2022-08-01 → 08-04. Purpose: stability of tides + currents + atmosphere at 2 km, and the hourly
`croco_surf.nc` that croco-rivers uses as `wet_reference` (always-wet cells for the carve).
- Speed: 2.5 s/step steady (190 steps in 481 s) → ~3 h for 3 days. Expected ~1.25 (4 km 0.31 × 4 cells);
  2× slower than that. Not yet explained (cache / memory bandwidth?); try 12 ranks (NP 2 × 6) next.
- Result: `MAIN: DONE`, 3 days, 11,479 s wall (191 min, 2.66 s/step incl. start-up and output).
  No blow-up at dt 60 s.

## 04 rivers (`04_rivers/`)

`rivers.toml` = the 4 km one with `wet_reference` → the 2 km 03a `croco_surf.nc` (3 days) and
`carve_max_cells` 16 → 32 (same distance, 64 km). → `sources_2022-08/` (log `croco_rivers.log`).
- First try stopped: `Copper 1/26 at (351, 322): no free land face to reserve`. At 2 km the delta
  coast is jagged: two coastal cells at a concave corner share one land cell, and one land cell
  can carry only one face. (Moving the delta box's east edge by 0.8 km just hit the next corner.)
- croco-rivers changed (alligator `rivers.py`, design `rivers.md` step 6, user OK
  2026-12-04 after the fact; 2 tests added, 86 pass):
  1. after placing every river, coastal cells are matched to distinct land 4-neighbours (largest
     matching; cells with any non-delta river first and always kept). A delta cell left without a
     land cell of its own is dropped and that delta's flow is spread over its other cells.
  2. reserving faces: if a source finds all its land faces reserved, a chain of moves frees one
     (a holder moves to another free face of its own).
  Both only act where the tool used to stop: the 4 km build re-made with the new code is
  byte-identical (psource text, sources.csv, croco_runoff.nc, grid h and mask).
- Result: 148 rivers → 155 sources (13,695 m³/s, as 4 km). Copper delta 26 → 23 cells (3 dropped,
  same total). 71 sources carved (4 km: 41), deepest carve 11 cells (to 2.32 m, upper Cook Inlet
  east side); 10 short channels (9 of them Copper delta cells, 0–1 of 2 cells).

### 04a (`04_rivers/04a_rivers/`): full stack, 3 days, dt 60 s, NDTFAST 40, 12 ranks

= gulf 04a cppdefs (unchanged: same physics and tracer settings, TNU2 0), param.h as 2 km 03a with
NP 2 × 6 and Msrc 200; croco.in = 4 km 04a with dt 60, end 2022-08-04, the 2 km sources.
- Speed: 12 ranks 1.37 s/step (350 steps in 481 s) vs 6 ranks 2.5 s/step (03a): 1.8× faster
  (the PC has 6 cores / 12 threads). ~1 h 40 min for 3 days.

## Checks

`analysis/noaa_compare.py`: the 4 km script with the run's own grid and the 4 km folder's cached
NOAA month files (fetches nothing). On 2 km 03a, hours 36–72 only (37 values; tides only 1.5 days
past the ramp): range model / observed: Alitak 3.12 / 3.16, Kodiak 2.23 / 2.33, Seldovia 4.86 /
5.10, Seward 2.93 / 2.83, Valdez 3.65 / 3.30, Nikiski 6.89 / 5.94 (+17 %), **Anchorage 5.62 / 8.47
(0.72; 4 km 0.61 over 10 days)**; correlations 0.97–0.999, lag 0 h. Cordova: the chosen cell (3.8 km
away, h −0, "wet 100 %") has a constant level, a pond on the flats: not a valid comparison.

### 04a result: `MAIN: DONE`, 3 days, 5,829 s wall (97 min, 1.35 s/step) — the stable 3-day run

No blow-up, no change of settings needed: dt 60 s, NDTFAST 40 worked first time for both runs.
Checks (`check_sources.py` from `sims/gulf/04_rivers`, base = 2 km 03a; output `check_sources.out`,
maps `check_sources_{copper,pws,upper_cook}.png`):
- Freshwater budget (S0 = 33): model / inflow day 1 0.731 / 0.558 km³ (1.31), day 2 1.19, day 3 1.11;
  since day 1: 1.13 (day 2), 1.06 (day 3). 4 km 04a: 0.96 over days 2–10. Only 3 days here; not
  investigated further.
- No coastal cell of any source dries (0 sources; 4 km before the carve: many).
- 49 of 155 sources flagged by the head-freshening test (head not ≥ 1 PSU fresher than ambient at
  the last hour); all small (≤ 39 m³/s, together 573 m³/s of 13,695). 4 km 04a: 65 flagged.
- **Negative salinity at the Susitna mouth** (source R61.275N150.575W, 2,541 m³/s, one face,
  carved 6 cells to 9.88 m): hourly surface S below 0 in 61 of 72 hours, in 17 cells, minimum −4.15
  (61.205N 150.569W, h 3.9 m, beside the carved channel); daily means down to −0.30 (in the carved
  column, h 9.9 m). Everything else ≥ 0. The 4 km 04a has the same thing, smaller: one cell, −0.87,
  at 61.250N 150.586W (h 0.0), in its first 72 h (not noticed before). Tracer settings are 04a's
  (WENO5 is not positivity-preserving). Not touched: numerics / source layout are the user's call.
  Candidates to discuss: spread the Susitna over several faces (its real mouth is a wide
  multi-channel delta, like the Copper), or look at what WENO5 does next to wet/dry cells.
- Initial-file spurious currents (02 above): no trouble seen.

### 04b (`04_rivers/04b_susitna/`): Susitna as a delta (user, 2026-12-04)

User: spread the Susitna over a delta, as the Copper. Override in `rivers.toml`: delta box lon
−150.70..−150.48, lat 61.15..61.35 (GNIS: mouth point 150.576W, delta islands Barrel 150.634W, Big
150.620W, Delta 150.552W; Ivan River at 150.734W stays its own) → `sources_2022-08b/`: 161 sources,
Susitna 7 cells × 363 m³/s, all 7 carved (5–8 cells each, to 5.9–12.2 m): together one ~14 × 16 km
block ~10 m deep in the Susitna Flats. Checked by eye with `plot_inlets.py` → `sources_2022-08b/
inlets.png` (Susitna, Copper, Knik/Turnagain, west Cook Inlet): user "all looks good".
Run = 04a with the 04b sources; 3 days, 12 ranks.

Result: `MAIN: DONE`, 3 days, 5,745 s wall (96 min). **No negative salinity**: surface hourly minimum
0.00 (04a −4.15, in 17 cells, 61/72 h), daily means over all levels ≥ 0.05 (04a −0.30). Checks
(`check_sources.out`): freshwater budget day 1 1.39, day 2 1.24, day 3 1.14; since day 1: 1.16 (day 2),
1.07 (day 3) (04a 1.13 / 1.06); no coastal cell dries; 49 of 161 flagged, the same small rivers as 04a
(573 m³/s together); the 7 Susitna cells are not flagged.

### 04c (`04_rivers/04c_15days/`): 15 days of 04b (user, 2026-12-04, overnight)

User: "so long as things don't blow up feel free to run a 10-15 day run afterwards". Same build and
executable as 04b, end 2022-08-16 (restart written at day 10). Chained by `run_04c.sh`: starts only if
04b ends with `MAIN: DONE` and no `BLOW` (log `run_04c.log`). ~8 h expected.
Note: the carve's wet reference covers only 08-01..08-04; cells that first dry on the bigger tides
later in the run are not carved.
Started 04:04 UTC 2026-12-04 (04b clean).

Result: `MAIN: DONE`, 15 days (to 2022-08-16), 28,676 s wall (478 min, 1.33 s/step), restart at day
10 and end. No blow-up. Surface temperature in the daily means 1.07–21.78 °C.
- Salinity: daily means over all levels ≥ 0.00. Hourly surface S below 0 in 3 cells, 6 of 360 hours,
  all in days 8.5–11 (hours 204–262; the spring tides around the 2022-08-11 full moon, larger than the
  3-day wet reference saw):
  - Copper delta, 60.414N 145.534W (h 1.4) and 60.396N 145.534W (h 1.0), hours 204–205 and 228–229,
    minimum −2.27; ~4 km from source R60.425N145.525W (65.5 m³/s).
  - Susitna delta, 61.367N 150.638W (h 5.8), hours 237 and 262, minimum −0.48; ~4 km from Susitna 5/7.
- Drying: one source coastal cell gets shallower than 0.2 m: Susitna 5/7 (61.331N 150.638W, carved to
  5.85 m), 4 of 360 hours, from hour 237. All others stay wet.
- `check_sources.py` stops after the 3-day output (its no-river base, 2 km 03a, has 72 hours), so no
  freshwater budget past day 3. A 15-day budget needs a 15-day no-river run.

## Cook Inlet mixing: 2 km 04c vs 4 km 04a month, days 1-15 (user, 2026-12-04)

`analysis/cook_any_grid.py`: runs the 4 km `cook_exchange.py` / `estuarine.py` with sections found on any grid
at the same face latitudes (on the 4 km grid: Forelands and upper cell identical to the originals; mid/lower
sections drop 1-3 half-dry west faces), plus `cross` (depth-mean S across each section). Both grids run through
it, days 6-15 means. `cook_exchange.py` itself needs ≥ 20 days, so the box budgets were done with its
functions for days 5/10/15. Rivers differ slightly (2 km: Susitna delta); totals the same (4,356 / 4,381 m³/s
north of the Forelands).
- Lateral (side-to-side) exchange at the Forelands, as freshwater (+ = up-inlet): 2 km −900 m³/s, 4 km +44
  (≈ 0). Mid inlet: −829 vs −129. Vertical exchange ≈ 0 at both (column mixed: top / bottom 26.80 / 26.87).
- Across the Forelands (depth-mean S, west → east): 2 km 26.0 26.6 26.9 27.1 27.0 … 26.5 (fresh at both
  shores, west edge freshest, saltier west-centre); 4 km 26.5 26.6 26.5 26.5 26.4 26.2 (flat). Mid inlet: both
  fresher on the east (Kenai) side, saltier middle.
- Upper inlet (north of the Forelands), share of river water that has left: day 5 10 % (4 km 23 %), day 10
  17 % (23 %), day 15 28 % (26 %); days 10-15 export ~2,100 m³/s vs ~1,400 (of ~4,400 in). Both still filling.

### 04d (`04_rivers/04d_aug11-22/`): 04c continued, 08-11 → 08-22 (user, 2026-12-04)

User: fill ~6 h while at work and leave a restart. 04c wrote one restart (08-11 00:00, day 10; its DT_RST
240 h, and the 15-day end was not a multiple), so 04d restarts from that (`NRREC 1`, `../04c_15days/
croco_rst.nc`) and runs 11 days to 08-22 00:00; same build and binary. DT_RST 24 h with NRPFRST −1 (one
record, overwritten daily: `wrt_rst.F` record = 1 + mod(n − 1, 1)), so `croco_rst.nc` ends at 08-22 00:00 for
the next leg (to 08-31 23:00, ~10 days, ~5.3 h). `EXACT_RESTART` is off: step 14400 KE equals 04c's, step
14410 differs in the 4th digit. Started 16:04 UTC, ~5 h 50 min expected (31.9 min per model day in 04c).
04d result: `MAIN: DONE`, 11 days, 20,518 s wall (342 min, 31.1 min per model day); `croco_rst.nc` at 08-22
00:00. Surface S below 0 in 2 cells, 3 of 264 hours (Copper delta 60.414N 145.534W, min −1.15, 08-17 06-07 h;
Susitna delta 61.367N 150.638W, −0.48, 08-11 22 h, as 04c); daily means ≥ 0.00.

### 04e (`04_rivers/04e_aug22-31/`): 04d continued, 08-22 → 08-31 23:00 (user, 2026-12-05)

The last leg of the month: restart from 04d's 08-22 00:00 record, end 08-31 23:00 (one bulk record before the
HRRR file's last, SKILL.md lesson). DT_RST 239 h: one restart written at the end. Started 02:22 UTC, ~5.2 h
expected. Restart step KE equals 04d's last (3.557913243E-03).

## Analysis: bathymetry and stratification on the shelf, August vs April (user, 2026-12-08)

User asked what April's bathymetry/stratification analysis (`sims/gulf_2km_apr/NOTES.md`, same title) looks
like in August. Same script, `sims/gulf_2km_apr/analysis/shelf_bathymetry.py --aug` (04c Aug 1-10, 04d Aug
11-21, 04e Aug 22-30: 30 daily means; springs Aug 10-13, neaps Aug 18-21 from the FES synthesis; the shared
loader `cook_stratification.py` got an optional per-run time cutoff for the overlapping legs, April unchanged)
-> `analysis/shelf_bathymetry_aug.txt`, `_maps.png`, `_bins.png`.

Share of shelf cells with bottom - surface sigma > 0.5 kg/m3, month (April in brackets):
- by depth: 0-25 m 47 % (6), 25-50 m 76 % (3), 50-75 m 99 % (5), 75-100 m 100 % (9), >= 100 m 100 % (57-97).
  Median sigma difference 0.4-3.0 kg/m3 (April 0.03-1.0).
- Initial state Aug 1 (GLORYS): 70 % at 0-25 m, 100 % below 25 m. No ~100 m step: the summer pycnocline sits
  above the banks.
- What is left mixed is shallow and tidal: at 0-50 m, log10(h/U^3) < 2.7 31-59 % stratified, >= 3.2 74-99 %.
  On the map: Cook Inlet north of ~59.5N, Shelikof's west side, the shallows SW of Kodiak, i.e. inside the
  2.7 contour. So in August Simpson-Hunter is the control; in April it is the winter mixed layer (~100 m).
- Plains: 100 % stratified in every SH class (April: as their depth). Troughs vs banks at fixed depth: no
  difference below 50 m (all 100 %); at 0-50 m banks 48-81 %, troughs 30-59 % (few trough cells there).
