# 01 tides

Second step of the gulf model: tides at the open boundaries (and the tidal potential), on top of
the 00b setup (stratified, at rest). Grid: `../00_grid_rest/croco_grd.nc` (symlinked here, because
pytools reads the grid from the folder it writes to).

## Tide forcing file (2026-12-01)

- Data: `data/tides/gulf_of_alaska/` (repo root) from `croco-aviso-tides --grid ../00_grid_rest/croco_grd.nc` (grid + 1°):
  FES2022b heights (`ocean_tide_extrapolated`, 1/30°) + FES2014a currents (1/16°), 8 waves
  M2 S2 N2 K2 K1 O1 P1 Q1. Remote files and checksums in `SOURCES.md` there.
- `tides.ini` → `croco_tide_fes2022.nc` (19.5 MB) with croco_pytools `make_tides.py`:
  currents on, tidal potential included (used only with POT_TIDES, off in stock COASTAL), origin
  1900-01-01. Built for TIDES_MAS (stock COASTAL; pytools `tuto.tide.rst` warning): `use_calendar =
  True`, no nodal correction on SSH (CROCO computes it during the run), nodal correction on currents
  for 2022-08-01 (kept in the file, as pytools requires). Rebuilt that way 2026-12-01 14:07.
- Run it from `$PYTOOLS_DIR/prepro`: it reads `./Modules/tides.txt` relative to the working
  directory. `cd $PYTOOLS_DIR/prepro && python make_tides.py <abs path>/tides.ini`.
- **`make_tides.py` exits 0 on errors** (bare `sys.exit()`): check the log for `ERROR` and that the
  file exists. First try failed that way: the cropped FES files were in 0–360 longitudes, and pytools
  only wraps longitudes for global data (`tides_tools.py` 638–672). Fixed in `croco-aviso-tides`
  (lon now written in the grid's convention).
- FES2014a currents are fill (no data) at coastal cells (33 % of the cropped grid). pytools filled
  them: no wet cell has a NaN or fill value in any wave (how it fills was not looked up).

M2 in the file (wet cells; Cmax = semi-major axis of the current ellipse):

| | wet cells | M2 amplitude | M2 Cmax | Cmax on shelf < 200 m |
|---|---|---|---|---|
| west edge, 156W | 100 | 0.69–1.33 m | 0.035–0.40 m/s | 0.09–0.40 m/s |
| east edge, 144W | 168 | 0.86–1.03 m | 0.006–0.065 m/s | 0.027–0.065 m/s |
| south edge, 54N | 176 | 0.69–0.86 m | 0.019–0.036 m/s | — |
| whole domain | | up to 3.76 m (upper Cook Inlet) | up to 2.49 m/s | |

Tidal potential amplitude (M2): 3.7–5.7 cm. Not yet compared with NOAA station constants.

## How the tide gets in (checked in the source)

- CROCO adds the tide only to the boundary arrays: SSH to `zetabry_*` if `Z_FRC_BRY`, currents to
  `ubarbry_*`/`vbarbry_*` if `M2_FRC_BRY` (`clm_tides.F` 392–441, 530–571). Without `FRC_BRY` the tide
  never enters. `ANA_BRY` sets the boundary value to the model's current edge value
  (`analytical.F`), so the tide would be added on top of that each step: not used.
- So each run has a boundary file (`croco_bry.nc`); for 01a it is at rest (zeros, uniform T/S). The
  later boundary currents (GLORYS) replace the zeros in the same file.
- `TIDERAMP`: tide amplitude × tanh(time in days), ~1 day ramp (`clm_tides.F` 89).
- `POT_TIDES` (off): adds the equilibrium tide `Ptide` (sum of `POT_Tamp cos(ωt − POT_Tphase)`) as
  a surface pressure, `P − g·Ptide` (`prsgrd.F` 203): the direct pull of Moon and Sun inside the box.
  M2 potential here 3.7–5.7 cm. Possible later as its own step.
- One month separates M2, S2, N2, K1, O1 (and Q1 from O1); K1/P1 and S2/K2 need ~183 days.

## 01a: barotropic tide (agreed 2026-12-01)

Uniform T/S (20 °C, 35, as 00a), at rest, so the result is the depth-averaged tide alone and compares
cleanly with FES. 01b will add 00b's stratification.

- Seeded from 00b (`cppdefs.h`, `param.h`, `jobcomp`, `croco.in`). Changes, marked `gulf 01a`:
  `TIDES` on (stock tide block: `SSH_TIDES`, `UV_TIDES`, `TIDES_MAS`, `TIDERAMP`; `POT_TIDES` off);
  `OBC_WEST`, `OBC_SOUTH`, `OBC_EAST` open (north edge is all land); `FRC_BRY` on (stock:
  `Z_`, `M2_`, `T_FRC_BRY`); `SPONGE` off, to see what the open edges do.
- `make_inputs.py` → `croco_ini.nc` (00b's writer, uniform T/S, `scrum_time` 2022-08-01 in days since
  1900) and `croco_bry.nc` (at rest, two times bracketing the run).
- Run: 2022-08-01 → 09-02 (32 days), analysed over the last 30, built up in stages (10 days first).
  Hourly history: zeta, ubar, vbar, Omega. **dt 120 s** (240 s blew up, see below), NDTFAST 40, 2 ranks.
- First a 2-day test: stability, s/step, vertical Courant on the Cook Inlet flats.

Outputs (agreed):
1. Harmonic analysis (utide) of hourly zeta, ubar, vbar: M2, S2, N2, K1, O1 amplitude/phase maps,
   and model − FES2022 difference maps.
2. Model vs NOAA harmonic constants at ~8 stations (Anchorage, Nikiski, Seldovia, Seward, Kodiak,
   Cordova, ...), from a small fetch script here.
3. Boundary check: M2 model − FES within 10 cells of each open edge; max |ubar| there.
4. Wet/dry: largest dry area in Cook Inlet at spring tide.
5. Max vertical Courant (|ω| dt / Hz) and where; s/step; `MAIN: DONE`.
6. Movie: SSH and depth-mean speed over one spring–neap cycle.

## 01a results

### Blow-ups at dt 240 s (2026-12-01)

All runs in `01a_barotropic/`, each in its own folder with its `croco.in` / `croco.log`.

| Run | dt | barotropic filter | Result |
|---|---|---|---|
| `test1_*` (2 days) | 240 | `M2FILTER_NONE` (stock) | `STEP2D` blow-up, step 435 (hour 29) |
| `diag_orig_3min` | 240 | NONE | same, output every step |
| `diag_A_m2filter` (1.25 d) | 240 | `M2FILTER_POWER` | ran |
| `diag_B_dt120` (1.25 d) | 120 | NONE | ran |
| `run10d_blowup` | 240 | POWER | blow-up, step 714 (hour 47.6) |
| `diag_C_filter_everystep` | 240 | POWER | same, output every step |
| `diag_B2_dt120_filter` (3 d) | 120 | POWER | ran |
| `run10d_filter` (10 d) | 120 | POWER | ran |
| `run10d_nofilter` (10 d) | 120 | NONE | ran |

- Where and what: always the western Cook Inlet trough near Tyonek (60.6–60.8N, 151.4–151.7W, h 25–45 m,
  next to the flats), where the tidal currents reach ~3 m/s. Sea level there flips sign every step
  (a 2·dt oscillation) and grows ~15 % per step until `STEP2D` stops (VMAX 122 m/s / 5.3e6 m/s). The
  vertical Courant number there stays ≤ 0.1; the wet/dry switches nearby only follow the oscillation.
- A numerical mode, not physics. With the filter it grows more slowly (hour 47.6 instead of 29); a
  smaller dt removes it. Horizontal advective Courant at dt 240: ~0.2 + 0.2 in x + y, under the WENO5
  limit (~0.89) but enough with the trough's steep gradients. Which term is responsible was not
  isolated.
- **Decision (user, 2026-12-01): stock `M2FILTER_NONE`, dt 120 s.** Later also `VADV_ADAPT_IMP` (below). At dt 120 the two 10-day runs give
  the same sea level at all points to ~1 cm (filter or not).

### 10 days, dt 120, `M2FILTER_NONE` (`run10d_nofilter/`, `analysis.txt`)

1. `MAIN: DONE`, 5101 s wall, 0.708 s/step (2 ranks; another run alongside on other cores).
2. Max vertical Courant 28.6 (hour 85, 61.39N 149.83W, h −3.4 m: upper Cook Inlet flats), > 1 in 7 of
   241 hours. With the filter: 41.4 and > 1 in 80 hours (cause not looked at). Open problem:
   `VADV_ADAPT_IMP` candidate.
3. Cook Inlet dry area: 177–1342 km² (box with 31,340 km² of water cells).
4. Max |ubar| within 10 cells of the edges: west 1.48, east 0.42, south 0.08 m/s.
5. Sea level vs a FES prediction (8 waves, utide astronomical arguments and nodal factors), hours 36–240.
   The prediction was checked first: next to the west edge, model and FES agree to rms 2 cm, lag 0.

   | Point | range model / FES (m) | std ratio | rms diff (m) | lag | corr |
   |---|---|---|---|---|---|
   | west edge | 3.75 / 3.76 | 0.99 | 0.02 | 0 | 1.000 |
   | deep 55N 148W | 3.25 / 3.28 | 0.98 | 0.02 | 0 | 1.000 |
   | Kodiak | 3.35 / 3.33 | 1.00 | 0.04 | 0 | 0.999 |
   | Seward | 4.24 / 4.07 | 1.04 | 0.05 | 0 | 1.000 |
   | Cordova | 5.13 / 4.63 | 1.11 | 0.15 | 0 | 0.997 |
   | Seldovia | 6.59 / 6.55 | 1.00 | 0.08 | 0 | 0.999 |
   | Nikiski | 7.84 / 7.67 | 1.06 | 0.49 | 0 | 0.971 |
   | Anchorage | 11.86 / 8.91 | 1.39 | 1.14 | 0 | 0.968 |

   Anchorage: the model cell (h 10 m) sits next to the flats and FES uses its nearest point; not a
   fair comparison yet.
6. `tide_movie.mp4`: sea level and depth-mean speed, hourly.


### `VADV_ADAPT_IMP` (`run10d_vadv/`), kept (user, 2026-12-01)

Adaptive implicit vertical advection (Shchepetkin 2015): the part of the vertical velocity above a
Courant threshold is treated implicitly (`omega.F` 57–67); it forces splines vertical advection for
momentum and tracers (`cppdefs_dev.h` 391–395, 513–518). The history `omega` is the sum of both parts
(`wrt_his.F` 770), so the Courant numbers below are still the flow's.

Same as `run10d_nofilter` otherwise. Result: `MAIN: DONE`, 4437 s (ran alone). Max vertical Courant
26.6 (> 1 in 8 of 241 h). Sea level at the 8 points: rms difference to `run10d_nofilter` 0.0 cm (0.1
Nikiski, 3.3 Anchorage). Upper Cook Inlet flats (h < 5 m, north of 60.6N, 1184 km²): max depth-mean
speed 2.29 → 2.31 m/s, dry area 44–977 km² in both. Largest speed difference anywhere 0.12 m/s.
Barely matters here: with uniform T/S the tidal current is nearly depth-uniform. Kept for 01b, where
vertical advection carries T and S across the flats.

Config in `01a_barotropic/` = `run10d_vadv` (binary identical). Restart for continuing:
`run10d_vadv/croco_rst.nc` (2022-08-11).

### Against NOAA tide gauges (`noaa_compare.py` → `run10d_vadv/noaa_compare.txt`, `.png`)

All 8 NOAA water-level stations in the box; hourly verified heights and NOAA predictions, MSL, GMT
(cached in `noaa/`). Model cell: nearest cell wet in ≥ 95 % of hours. Hours 36–240.

| Gauge | model cell | range model / obs (m) | std ratio | rms (m) | lag | corr | vs prediction: std ratio, rms | weather (m) |
|---|---|---|---|---|---|---|---|---|
| Alitak | 0.4 km, h 16 | 4.54 / 4.44 | 1.02 | 0.16 | 0 | 0.996 | 1.01, 0.08 | 0.06 |
| Kodiak Island | 3.9 km, h 21 | 3.35 / 3.46 | 1.00 | 0.17 | 0 | 0.994 | 1.00, 0.09 | 0.05 |
| Seldovia | 2.1 km, h 15 | 6.59 / 6.62 | 1.03 | 0.22 | 0 | 0.997 | 1.02, 0.15 | 0.06 |
| Seward | 2.4 km, h 31 | 4.24 / 4.11 | 1.05 | 0.21 | 0 | 0.995 | 1.04, 0.11 | 0.05 |
| Cordova | 4.2 km, h 7 | 5.16 / 4.83 | 1.10 | 0.18 | 0 | 0.993 | 1.10, 0.15 | 0.07 |
| Valdez | 2.1 km, h 37 | 5.16 / 4.67 | 1.15 | 0.33 | 0 | 0.994 | 1.14, 0.19 | 0.06 |
| Nikiski | 1.3 km, h 13 | 7.84 / 7.27 | 1.10 | 0.43 | 0 | 0.977 | 1.10, 0.50 | 0.13 |
| Anchorage | 8.1 km, h 2, wet 97 % | 7.14 / 10.02 | 0.97 | 1.04 | 0 | 0.949 | 1.00, 0.99 | 0.21 |

(weather = std of observed − NOAA prediction; lag at hourly resolution, i.e. within ±30 min)

- Open coast and lower Cook Inlet within 0–5 % of the gauges. Prince William Sound (Cordova, Valdez)
  and Nikiski 10–15 % high, as against FES: a model feature, not FES.
- Anchorage is not resolved at 4 km: the nearest cell that stays wet is 8 km away and 2 m deep, so
  the model clips low water (range 7.1 m vs 10.0 m).

## 01b: tides + stratification (`01b_stratified/`, 2026-12-01)

Config = 01a (`run10d_vadv`: dt 120, `M2FILTER_NONE`, `VADV_ADAPT_IMP`) with:
- initial file: 00b's `croco_ini.nc` (symlink; GLORYS 2022-08 area-mean profile, at rest);
- boundary file: the same profile on the W/S/E edges, zeta = ubar = vbar = 0 (`make_inputs.py`);
- history: hourly zeta, ubar, vbar, u, v, temp, salt (7.5 GB).

Scripts: 01a's `analyze.py` and `noaa_compare.py` (`python ../01a_barotropic/analyze.py ../01b_stratified`)
plus `analyze_strat.py` (outputs 7–10).

### Results (10 days, `MAIN: DONE`, 4421 s, 0.614 s/step)

1–6 (`analysis.txt`, `noaa_compare.txt`): sea level is the same as 01a to within 1–2 %.
- Max vertical Courant 5.04 (01a: 26.6), same cell on the upper Cook Inlet flats (h −1.3 m); > 1 in
  7 of 241 h. Why it dropped is not checked.
- Cook Inlet dry area 177–1342 km² (as 01a). Edge max |ubar|: west 1.41, east 0.49, south 0.09 m/s.
- vs FES: open coast std ratio 0.98–0.99, lag 0; Cordova 1.10, Nikiski 1.05, Anchorage 1.39.
- vs NOAA (std ratio vs observed): Alitak 1.01, Kodiak 0.99, Seldovia 1.02, Seward 1.04, Cordova 1.08,
  Valdez 1.13, Nikiski 1.09, Anchorage 0.96 (range 7.14 / 10.02 m, not resolved).

7–10 (`analysis_strat.txt`): initial range temp 1.083–12.901 C, salt 31.444–34.683.
7. Outside the initial range: temp max 147 cell-levels in one hour, largest excursion 0.147 C (hour 70);
   salt max 115, 0.013. Mostly deep columns (median h ~5.5 km at hour 70), bottom and upper levels.
8. Bottom − top density < 0.1 kg/m³ ("mixed"): 4053 km² initially → 18672 km² (mean of the last 25 h),
   all on the shelf; no inverted columns. Map: `strat_mixing.png`.
9. Max |u − ubar|: shelf 2.25 m/s (hour 234), slope 0.66, deep 0.46; 00b's PGF error 0.069 / 0.133 /
   0.046. The shelf max is one Kodiak strait cell (57.98N 153.00W, h 8.5 m, |ubar| 2.45): there the
   bottom-friction profile (slow near the bed) makes u − ubar large. Shelf p99 0.5–0.8 m/s. Not a
   clean baroclinic measure in strong tidal flow.
10. `surface_movie.mp4`: surface temperature and surface speed with arrows.

Verdict: tides + stratification stable for 10 days at dt 120 s.
