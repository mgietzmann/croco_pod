# 04 rivers

Fifth step of the gulf model: river freshwater as point sources (`PSOURCE_NCFILE`), on top of 03
(atmosphere + currents + tides). Being planned with the user, 2026-12-02.

## Data

- Discharge: GloFAS v4.0 historical (`cems-glofas-historical`, daily, 0.05°, "consolidated"),
  2022-07 → 09, in `data/rivers/gulf_of_alaska/raw/glofas/` (pytools `download_glofas_river.py`,
  `glofas.ini` there). Variable `avg_dis`; each record is the mean of the previous 24 h, stamped at the
  end of that day (`valid_time` 2022-07-02 00:00 = mean of 07-01). Longitudes 0–360.
- Drainage: GloFAS v4.0 auxiliary `ldd_glofas_v4_0.nc` (flow direction, 5 = river end) and
  `uparea_glofas_v4_0.nc`, from ECMWF's "GloFAS auxiliary data" page
  (`https://confluence.ecmwf.int/download/attachments/242067380/<file>`), in `raw/glofas_aux/`
  (`SHA256SUMS`). Same 0.05° grid as the discharge (checked: identical lon/lat over the crop).
- Gauges: USGS NWIS daily values, August 2022 (m³/s): Copper 5,381 (Million Dollar Bridge), Knik 778,
  Kenai 464, Matanuska 332. Susitna: no gauge data after 2014 (Susitna Station) / 2021-08-15
  (Sunshine). Water temperature measured (daily mean, Aug): Kenai 12.0, Willow Cr 8.9, Matanuska 7.1,
  Little Susitna 6.9 °C; not at the Copper or Knik.

## Findings

- pytools' GloFAS outlet finder (`read_river_netcdf` with `Qmin`) is not usable here: it accepts only
  river ends next to GloFAS's ocean and found 69 small streams (366 m³/s), missing the Copper, Knik
  (their GloFAS ends are 13–19 km inland of GloFAS's coastline) and Susitna (reason not found).
- With the drainage map every river has exactly one end cell, which holds the river's total flow.
  Tributaries end in their main river (checked: Chitina → Copper end cell, Yentna → Susitna end cell),
  so no river is counted twice. Rivers draining to Bristol Bay (Kvichak 918, 327 m³/s, …) end west of
  the box.
- GloFAS vs USGS, August 2022 mean: Copper 0.72, Knik 0.71, Kenai 0.73 (daily correlation 0.73–0.76):
  GloFAS ~28 % low. Matanuska not comparable (its gauge is too close to the Knik's at 0.05°).

## Decisions (user, 2026-12-02)

1. GloFAS for every river, checked against USGS gauges; USGS series replace GloFAS for the gauged
   rivers (Copper, Knik, Kenai, Matanuska); others raw GloFAS (no scaling).
2. River temperature (revised 2026-12-02, user: "fine for now", may revisit): own USGS series where
   measured (Kenai 12.0, Matanuska 7.1, Little Susitna 6.9 °C Aug mean); basin glacier ≥ 5 % → the
   Matanuska series (glacial); < 5 % → the Willow Creek series (8.9: no glacier, no big lake). Nothing
   else gets the Kenai's 12 °C: it is lake-warmed (Skilak Lake). The first rule (nearest gauge) gave
   1,700 m³/s of glacial west Cook Inlet / outer Kenai water the Kenai's 12 °C. Glacier fraction:
   RGI 6.0 accumulated on GloFAS drainage (`data/rivers/gulf_of_alaska/glacier_fraction.py`).
   Gauges: Kenai 9.4 %, Matanuska 10.7 %, Little Susitna 2.3 % (6.9 °C: high snowmelt basin, cold
   without glaciers), Willow 0 %. Four gauges cannot calibrate this; lake-fed Kodiak rivers likely
   run warmer than Willow's.
3. Membership: a river counts if GloFAS's drainage ends it at an end cell inside the model box. No
   distance filter; end cells > 25 km from model water are listed for review (only Turnagain Arm's
   six, ~89 m³/s, whose arm the 4 km grid does not resolve: they go in at the arm's mouth).
4. Which rivers: the largest ones that together carry 90 % of the August GloFAS flow: 146 rivers
   (≥ 6.0 m³/s) of 727 (≥ 1 m³/s, 12,707 m³/s total), in 124 distinct coastal cells.
5. Placement: at the head of a short channel cut into the land (skill lesson), not on the bare coast.

Figures: `glofas_outlets_aug2022.png` (first, peak-based count, superseded), `glofas_river_ends_ldd.png`
(river end cells by sea connection).

## Placement preview (`preview_placement.py`, 2026-12-02)

For checking by eye before any tool spec (user). 148 rivers (90 % of GloFAS's 12,797 m³/s from 733
end cells) → 123 sources (coastal cells); 13,695 m³/s after the USGS replacement. Coastal cell =
water with land directly N/S/E/W (diagonal contact left the Susitna without a land face).
Channels: 2 land cells towards the river's upstream direction, touching no water outside the
coastal cell's 3 × 3; 5 sources left shorter. GloFAS joins the Knik and Matanuska at one end cell
(one source, USGS sum). Outputs: `rivers_preview.png`, `.csv`, `.txt`, `.geojson` (for real maps).

Splits (user, 2026-12-02): the Copper (USGS 5,381 m³/s) is spread evenly over the coastal cells of
its delta front (145.45–144.90W, 60.25–60.50N, the span of its distributary mouths in USGS GNIS;
user: "a pretty evenly spread delta" on their map): 8 cells, 673 m³/s each. The Knik (778) and
Matanuska (332), joined in GloFAS, are two rivers at their GNIS mouths (61.471N 149.406W,
61.497N 149.270W), but both fall in the same coastal cell at the head of the one-cell-wide Knik Arm.
GNIS mouth points: `copper_delta_candidates.png/.geojson` (GNIS file in
`data/rivers/gulf_of_alaska/raw/gnis/`). Now 129 sources.

Temperature and glacier views: `rivers_temps.png`, `rivers_glacier.png`; `temp_C`, `temp_from`,
`glacier_pct` in the CSV and GeoJSON. Glacier fraction of the sources: Prince William Sound and outer
Kenai coast 40–90 %, Copper 22 %, west Cook Inlet 10–30 %, Kodiak / Alaska Peninsula 0–10 %.

## 04a setup (2026-12-02)

`04a_rivers/` = 03a + `PSOURCE`, `PSOURCE_NCFILE` (stock `PSOURCE_NCFILE_TS`), `Msrc` 30 → 150
(param.h), grid / initial / runoff from `croco-rivers` (`sources_2022-08c/`), psource block from its
`croco_in_psource.txt`. Check: `check_sources.py RUN_DIR BASE_DIR [SOURCES_DIR]` (per-source
freshening, freshwater budget vs the inflow, dry coastal cells and head sea level, salinity maps).

1-day runs (2022-08-01, 6 ranks, ~3m50s, `MAIN: DONE` each):
- `test1d` (`sources_2022-08`): face signs right (big sources' heads go fresh: Susitna 13 → 0, Knik
  12 → 0.3, Copper 16–22 → 1–3). But 28 sources (6,321 m³/s) enter at coastal cells that dry part of
  the tide; the Copper's 8 (h −3 to −4.6 m) were wet 0–4 of 24 h and the river ponded 3.4–3.9 m above
  MSL behind them. Also: the initial sea level of a dry flat is pinned at its mud surface (4.2 m at
  the Copper) and the channels copied it.
- Decision (user): option A, carve: `croco-rivers` Behaviour 6a (`wet_reference` = 03a's hourly
  surface file, 10 days): a source whose coastal cell dries is cut through to the nearest always-wet
  cell ≥ `channel_min_depth` deep, deepened to that cell's depth; carved cells take that cell's
  initial values.
- `test1d_b` (`sources_2022-08b`, without the depth rule): Copper fixed, but the Knik's coastal cell
  (h −1.71, wet in 03a only as a perched pond) dried once a neighbour was carved into it → the
  ≥ `channel_min_depth` rule; then the Knik had no deep water within 6 cells.
- Upper Knik Arm (`knik_bathy.png`, `knik_bathy.py`): 15 cells (60 km) of 0.1–3.8 m above-MSL "flats"
  in the model, where the 46 m source bathymetry has a 10–60 m deep channel. Cause: `hraw` is the
  4 km cell average with land capped at +20 m (`00_grid_rest/build_grid.py`); the arm is 2–5 km wide,
  so each cell averages channel, flats and banks. Smoothing is not it (h ≈ hraw).
  Decision (user): carve it (`carve_max_cells = 16`): "the channel is what we want here".
- `test1d_c` (`sources_2022-08c`: 41 sources carved, upper Knik Arm to 5.42 m): every coastal cell wet
  all day; Knik head 13.7 → 0.7, coast 17.0 → 2.2; freshwater budget 0.51 / 0.56 km³ (0.91; per-cell 03a reference, superseded: see 04a results 2). Tide
  range over the day at Anchorage's cell (on the carve) 0.96 m (03a) → 2.46 m; Nikiski 3.71 vs 3.85,
  Seldovia 3.19 vs 3.13 m (unchanged). Upper Cook Inlet's tide is likely too small in all runs so far
  (not checked against Anchorage's observed range): same grid averaging, a step-00 question.

### 04a, 10 days (2022-08-01 → 08-11, 6 ranks): `MAIN: DONE`, 2237 s, 0.311 s/step

Analyses: `run_analyses.sh` (`analyze_rivers.py` + check_sources + the 01-03 scripts). The 01-03 scripts
read the original grid: their vertical Courant on carved cells is meaningless (14,905; with the carved
depths the max is 4.67, at (194, 88) near the Turnagain mouth sources; 03a 1.31).
1. Plumes (`rivers_maps.png`, `rivers_movie.mp4`): the Copper plume stays on the delta front, 145–147W,
   and turns north at ~146.7W towards Hinchinbrook Entrance; upper Cook Inlet 3–6 fresher at the
   surface. Area ≥ 1 fresher than 03a on day 10: PWS + Copper 3,053 km², Cook Inlet 2,571 km².
2. Freshwater budget: matches the inflow. Measured as freshwater content sum(V) − sum(V S)/33 with
   one reference salinity, 04a − 03a, minus the same at the start (initial files). Added since day 1:
   9.29 vs 9.73 km³ inflow on day 10 (0.96; days 2–10 0.90–1.09). Day 1 itself is 1.00 vs 0.56 km³:
   the spin-up of the new geometry (1-day runs: 0.77 with channels only, 0.93 with some carving, 1.00
   with the Knik carve), not river water. All within ~80 km of the sources.
   First measured with 03a's salinity as a per-cell reference: 1.24–1.34 × the inflow. Wrong: with a
   reference that varies from cell to cell (15 in upper Cook Inlet to 32 offshore), salt that 04a's
   circulation moves differently from 03a's counts as freshwater. One reference salinity is immune to
   mixing and moving salt (user asked how mixing was handled; 2026-12-02).
3. Seward line: no river signal yet in 10 days (inner-60 km surface S 29.60 → 29.50; westward
   transport +0.00–0.02 Sv vs 03a).
4. Surface rms vs GLORYS day 10: T 0.47, S 0.616 (03a 0.47, 0.630). Buoy SST as 03a (46061 Seal Rocks
   −0.30 → −0.21 mean).
5. Tides vs NOAA: as 03a except Nikiski better (rms 0.48 → 0.32 m, corr 0.975 → 0.993). Anchorage
   still under-tided: range 5.55 m vs 10.02 m observed (03a 5.49): the step-00 grid averaging.
   Max |ubar| 5.71 m/s, upper Cook Inlet (03a 6.24, same area). Edge bands as 03a.

### 04a, month (`04a_rivers/month/`, 2022-08-01 → 08-31 23:58, 6 ranks, 6954 s, 0.312 s/step)

Stopped 2 steps before 09-01 00:00: `GET_BULK - ERROR: requested time record 749 exceeds the last
available` (the HRRR file ends at 09-01 00:00 and CROCO wants the record after the end). Stable to the
end; hourly output through 08-31 23:00, daily averages 08-01 → 08-30 (08-31's is written at the end,
lost), restart 08-31 00:00. Accepted as is. Next time: end the run at least one bulk record before the
bulk file's last. Days 1-10 are identical to the 10-day run. Analyses: `run_analyses_month.sh`.
1. Against GLORYS (`rivers_glorys_maps.png`): surface S rms on the shelf (h < 200 m) 1.15 (day 10) →
   1.52 (day 20) → 1.73 (day 30). Cook Inlet gets saltier than GLORYS through the month (+4 to +6 on
   the west side and lower inlet by day 30). The Copper plume stays on its delta front, fresher than
   GLORYS there; GLORYS has a fresh coastal band along the whole coast that 04a does not form.
2. Seward line (`rivers_seward_days.png`): westward transport, inner 60 km, ~0 → 0.45–0.5 Sv from day 21;
   inner-60 km surface S 0.3–0.6 above GLORYS from day 12 (day 30: 29.99 vs 29.62); a fresher band
   (S < 28) right at the coast from day ~21.
3. Buoys, mean / rms (°C), 04a month | 02a month: 46001 −0.43/0.47 | −1.07/1.11; 46078 −0.31/0.45 |
   −1.24/1.45; 46077 +0.29/0.60 | +1.32/1.43; 46076 +0.01/0.62 | +0.73/0.97; 46061 −0.57/0.75 |
   +0.76/1.05; 46060 −0.62/0.83 | +0.67/0.90.
4. Slope transports vs GLORYS: 145.5W −7.4 to −7.9 vs −4.4 to −6.9 Sv (late month); 148W ~−14 vs ~−7.5
   Sv by the end (model ~2x).
5. Tides vs NOAA (hours 36-743): Seward 4.70/4.59 m range, corr 0.996; Nikiski 8.74/8.60, 0.995;
   Anchorage 6.75/11.03 m, corr 0.933 (under-tided, the step-00 grid averaging).
6. Movies: `salinity_movie_25h.mp4` (hourly surface S, 25 h mean current direction), `atmos_movie.mp4`,
   `surface_movie.mp4`, `tide_movie*.mp4`. Mean sea level (25 h) −0.135 → +0.008 m. The 01-03 scripts'
   vertical Courant on carved cells is meaningless (original grid), as before.

### Cook Inlet exchange (month run, `cook_exchange.py`; user: "it should at least get tidally mixed")

Box budgets (freshwater vs S0 = 33; box = all water connected north of a cross-inlet section; what left
= river inflow into the box − change in its freshwater content). Fluxes through the sections are not
usable: ±1.5e6 m³/s of tide through the Forelands vs ~4e3 m³/s of rivers, and means over records
holding no whole number of tidal cycles leave residuals of thousands of m³/s (first attempt: −8,900
m³/s "net" through the Forelands; the hourly box volume change matched the section flux, corr 1.0).

| Box (north of) | rivers in, 30 d | content change, model | left, model | content change, GLORYS |
|---|---|---|---|---|
| Forelands (60.75N) | 11.2 km³ (4,356 m³/s) | +8.0 (14.6 → 22.6) | 3.2 (28 %) | +0.5 (14.4 → 15.0) |
| mid inlet, Kalgin (60.21N) | 13.1 km³ | +9.9 (26.1 → 36.0) | 3.1 (24 %) | +1.7 (25.7 → 27.4) |
| lower inlet (59.56N) | 13.9 km³ | +5.9 (46.6 → 52.6) | 7.9 (57 %) | +3.1 (46.1 → 49.2) |

- The model's upper inlet keeps ~72 % of its river water for the month and is still filling (export
  past the Forelands 660 m³/s on days 1-10, ~1,400 m³/s later, against ~4,400 in). GLORYS's stays
  near steady. GLORYS's own runoff into the inlet is not known here, so its numbers are a reference,
  not the truth.
- Between the mid and lower sections the model loses ~4 km³ of its starting freshwater over the
  month: that water turns saltier (flushed by the ocean, not resupplied from up-inlet) — the
  +4 vs GLORYS at Nikiski / west side by day 30.
- Forelands tidal currents are strong and as in 03a: section-mean |vbar| up to 3.06 m/s, single cells
  up to 3.48 m/s at springs (03a over days 1-10: within ~0.1 m/s). The weak tide is further up
  (Anchorage range 6.75 vs 11.03 m observed).
- Not determined: why the exchange past the Forelands is this weak. Open candidates: the under-tided
  upper arms (4 km grid flats), and whether a 6-cell (22 km) Forelands section resolves the
  exchange (vertical/lateral structure) at all.

### Is horizontal mixing doing anything? (`04a_diag/`, `salt_budget.py`; user, 2026-12-03)

Config: 04a + `DIAGNOSTICS_TS` (output only; daily-averaged salt budget terms, `croco_dia_avg.nc`),
5 days from 08-01, `MAIN: DONE`, 22m43s. Horizontal mixing in 04a: `TS_DIF2` with `tnu2 = 0` (explicit
diffusion only in the sponge), no `TS_DIF_SMAGO`; the only interior horizontal mixing of salt is the
implicit numerical diffusion of `TS_HADV_WENO5`. Vertical: GLS k-ε, `Akt_bak = 0`.
CROCO's own guidance (docs 2.1.3: advection 4.3.2, diffusion 5.2.2, croco.in 17.2): `TS_HADV_RSUP3`
recommended for realistic runs ("strongly reduces diapycnal mixing"); no TNU2/TNU4 values, nothing on
WENO5 + explicit diffusion, nothing on estuaries. `TS_DIF_SMAGO` (with `UV_VIS_SMAGO` on, diffusivity =
the momentum Smagorinsky viscosity, `hmix_coef.F`), computed from the month run's currents: month mean
127 m²/s at the Forelands, 138 upper inlet, 34 lower inlet (peaks 313-517).
Diagnostic catch: with WENO5, `step3d_t.F` puts the WENO5 − C6 part (numerical diffusion) into THmix
but `t3dmix_S.F` then overwrites THmix with the explicit mixing (sponge only); `salt_xadv/yadv` hold
the centred (C6) part. So numerical diffusion = rate − all stored terms (exact cell by cell).

Results, days 3-5 (PSU m³/s; box = water north of the Forelands):
- Locally the model does mix horizontally: summed |numerical diffusion| over the box 3.2-4.0e5,
  against |centred advection| 0.9-1.8e6 and |vertical mixing| 2.3-2.5e5.
- Net across the box edge it does nothing for the exchange: −12,500, −8,100, −650 (slightly out of the
  box, i.e. not down-gradient), where exporting the missing ~3,000 m³/s of freshwater needs about
  +1e5 into the box. As an eddy diffusivity at the Forelands: −560 to −20 m²/s, against ~1,800 needed.
  Part of the residual sits next to river heads (not only at the section): an upper bound on
  anything numerical diffusion moves across the Forelands.
- Net centred advection per box swings ±1e6 day to day with the tide (it carries the tidal volume
  covariance of the daily-mean volume): not usable as an exchange flux.

### 04b: 04a + TNU2 = 1000 m²/s (`04b_tnu2/`, month, user 2026-12-03)

One change from 04a: `tracer_diff2` 1000 m²/s for T and S everywhere (`TS_DIF2`, `TS_MIX_S`: along
sigma levels); plus `DIAGNOSTICS_TS` (output only). 08-01 → 08-31 23:00 (one HRRR record before the
file's end): `MAIN: DONE`, 8394 s, 0.377 s/step (04a 0.312). Chain `run_04b.sh`.

| | 04a month | 04b | GLORYS |
|---|---|---|---|
| upper inlet: river water that left past the Forelands by day 30 | 28 % | 57 % | (steady) |
| days 20-30 export past the Forelands (inflow 4,567 m³/s) | 1,352 | 2,723 | |
| north of Kalgin: left by day 30 | 24 % | 46 % | |
| surface S day 30: upper inlet / Nikiski / Kamishak / Seward | 15.6 / 25.3 / 29.1 / 29.1 | 19.2 / 25.2 / 30.9 / 31.8 | 18.0 / 21.2 / 25.1 / 28.2 |
| shelf (h < 200 m) surface S rms vs GLORYS, day 10 / 20 / 30 | 1.15 / 1.52 / 1.73 | 1.51 / 1.73 / 2.06 | |
| mean surface S − GLORYS, day 30 | +0.10 | +0.38 | |
| Seward line inner 60 km surface S day 30; westward transport | 29.99; 0.45 Sv | 31.80; 0.60 Sv | 29.62 |
| slope transport 148W, days 2-3 (Sv) | −13.9, −16.7 | −24.0, −26.8 | −13.1, −13.0 |

- The exchange doubles: the upper inlet keeps 43 % of its river water instead of 72 %.
- But Cook Inlet salinity does not move towards GLORYS: Nikiski unchanged, the west side and the upper
  inlet saltier; the coast-wide fresh band is diffused offshore (Seward +1.8 saltier than 04a, +2.2
  than GLORYS); shelf rms and bias worse; slope currents much stronger. Some of the offshore change
  is likely the along-sigma diffusion over steep slopes (not separated).
- Salt budget: explicit diffusion carried little salt across the Forelands directly (net into the
  upper box +11,600 / −360 / +4,100 PSU m³/s on days 5 / 15 / 30); the export rose anyway, so the
  diffusion acted by changing the salinity structure the tide advects, not as a flux at the section.
  Numerical diffusion still ~0 net (−6,300 / −16,000 / −5,300).
- Tides as 04a (Nikiski 8.78 / 8.60 m, Anchorage 6.82 / 11.03 m).

### 04c: upper-inlet rivers moved to just south of the Forelands (`04c_forelands/`, 10 days; user 2026-12-04)

Test, not a configuration to keep: does bypassing the Forelands fix the mid/lower inlet? `rivers_forelands.toml`
= `rivers.toml` + `coast` overrides (19 rivers, ~4,370 m³/s): west-shore rivers (Susitna, McArthur, Beluga,
Little Susitna, …) to the West Foreland side (cells (187, 62), (187, 61)), east-shore (Knik + Matanuska via
their `mouths`, Knik Arm and Anchorage creeks, Turnagain, Chickaloon, Swanson) to the East Foreland side
((186, 67), (185, 68)). The build without the upper inlet's sources drops their carves, so the grid and
initial file are 2022-08c's (all carves and channels) + the 5 new Forelands channel cells
(`sources_2022-08_forelands/merged/`; every source face land|water). The Susitna got no channel (bare coastal
cell). Same keys and executable as 04a; 08-01 → 08-11, `MAIN: DONE`, 37m41s. (The first launch stopped;
a relaunch ~13:01 ran through.)

Day 10, 04a / 04c / GLORYS (`compare_cook.py`, `cook_movie.mp4`):
- Surface S: Forelands 26.4 / 25.2 / 24.9; Nikiski 26.5 / 25.2 / 25.3; Kalgin 28.4 / 28.3 / (GLORYS land);
  Kamishak 29.6 / 29.6 / (land); Kachemak mouth 29.3 / 29.3 / 28.0.
- Freshwater content (km³): north of the Forelands 17.07 / 15.36 / 15.36; north of Kalgin 29.33 / 29.10 / 26.93;
  north of the lower section 47.62 / 47.38 / 46.19.
- Just below the Forelands 04c matches GLORYS; from Kalgin down nothing changes in 10 days. The moved river
  water sloshes with the tide within ~60–80 km of the Forelands and piles up north of Kalgin as before
  (~2.2 km³ above GLORYS after 10 days). So the stall is not only the Forelands constriction: the mid inlet
  does not flush either — consistent with ~no irreversible horizontal mixing (salt budget). GLORYS's own
  river input to Cook Inlet is not known here.

### 04d: 04a + TS_HADV_RSUP3 (`04d_rsup3/`; user 2026-12-04) — dead end

One change from 04a: tracer advection `TS_HADV_WENO5` → `TS_HADV_RSUP3` (CROCO's recommendation for
realistic runs): C4 centred advection + flow-dependent rotated hyperdiffusion, coefficient (1/12)|u|dx³
(`hmix_coef.F`; Laplacian-equivalent ~700 m²/s at 2 m/s tidal currents, ~70 offshore). Active keys
(log): `TS_HADV_RSUP3 TS_HADV_C4 TS_DIF4 TS_MIX_ISO TS_MIX_IMP TS_MIX_ISO_FILT DIF_COEF_3D`
(our `TS_DIF2`, `TS_MIX_S` off), + `DIAGNOSTICS_TS`. 0.44 s/step (04a 0.31).
- 1-day test: `MAIN: DONE`. (Its domain freshwater budget vs 03a is not meaningful: the base differs
  in numerics too.)
- 10 days: blew up at step 1570 (day 2.18): NaN, then `MPI_ERR_TRUNCATE` as the ranks went down.
  From hour ~46 negative surface salinity at river mouths (Susitna −1.4 to −1.6, Copper delta −0.5 to
  −0.75): the centred C4 face values undershoot next to the 0-salinity river water (0, 0, 0 | 20 →
  face (0, 0) = [7·0 − (0 + 20)]/12 = −1.67); the hyperdiffusion does not keep up. At hour 51, S 259,
  T 124 °C at (194, 88)–(194, 89), drying flats (h 1.3 / −0.1 m) by the Turnagain-mouth sources
  (also the 04a max vertical Courant spot); not determined whether the isopycnal rotation or the
  undershoots set it off.
- Decision (user): dead end — a scheme that drives river water below 0 salinity is not usable with
  rivers, whatever the mixing direction (along sigma is unphysical on slopes anyway).

### 04e: 04a + TS_DIF_SMAGO with isopycnal mixing (`04e_smago/`, 3-day test; user 2026-12-04)

What CROCO ships: no configuration sets `TS_DIF_SMAGO` by hand. `cppdefs_dev.h` turns it on itself only
(a) with `TS_HADV_C4`: `TS_DIF2` + `TS_DIF_SMAGO` + `TS_MIX_ISO` (→ `TS_MIX_IMP`, `TS_MIX_ISO_FILT`), and
(b) with the LES-style `UV_VIS_SMAGO_3D` (coefficient 0.05, Prandtl 0.3). The ESTUARY and TIDAL_FLAT test
cases run WENO5, wet/dry, GLS and `TS_DIF2` with TNU2 = 0 (along sigma): zero explicit horizontal tracer
diffusion, like 04a. With `UV_VIS_SMAGO` on, `TS_DIF_SMAGO` diffusivity = the momentum Smagorinsky viscosity
(coefficient 0.1, hard-coded in `hmix_coef.F`).
- First try, `TS_MIX_GEO` (level surfaces): blew up at step 4 (VMAX 712 m/s). CROCO switches on the implicit
  vertical part (`TS_MIX_IMP`) for ISO and for TS_DIF4 + GEO, not for TS_DIF2 + GEO; the explicit vertical
  part of the rotated Laplacian is unstable on thin sigma layers.
- Then `TS_MIX_ISO` (CROCO's own pairing; active: WENO5, TS_DIF2, TS_DIF_SMAGO, TS_MIX_ISO, TS_MIX_IMP,
  TS_MIX_ISO_FILT): 3 days `MAIN: DONE` (17 min, ~25 % slower than 04a_diag), surface S 0.11-32.52, never
  < 0. So isopycnal rotation survives the drying flats with WENO5: points to RSUP3's centred advection, not
  the rotation, as what broke 04d (not proven).
- No effect: total horizontal mixing in the upper inlet (|cell sums|) 397k / 486k / 351k vs 04a 294k / 452k /
  402k PSU m³/s; net across the Forelands −27.6k / −5.8k / −7.7k (04a −25.3k / −16.7k / −12.5k); Cook Inlet
  surface S within 0.1 of 04a at every spot on day 3; freshwater north of the Forelands 15.09 vs 15.12 km³.
  (With TS_MIX_ISO the explicit routine adds to THmix, so salt_hmix holds numerical + explicit together.)

### Horizontal eddy diffusivity: where it stands (2026-12-04)

- The model's horizontal mixing of salt is the WENO5 numerical diffusion plus any explicit term; vertical
  mixing is GLS. Advection (incl. the tide) is reversible: the river water sloshes. The numerical diffusion is
  locally as large as vertical mixing but carries ~no net salt across the Forelands (K ~0 vs ~1,800 m²/s the
  freshwater budget asks for). Turbulence is far below 4 km or 2 km: an explicit eddy diffusivity is needed at
  any affordable resolution (user).
- Tried: constant TNU2 1000 along sigma (04b): export ×2, but shelf damaged (fresh coastal band diffused
  offshore, slope currents ~×2; part likely the along-sigma direction, not separated). RSUP3 (04d): negative
  salinity at river mouths, blew up — out. Smagorinsky + isopycnal (04e): stable, ~130 m²/s at the Forelands,
  no effect.
- No estuarine (gravitational) exchange in the model's Cook Inlet: the column is mixed top to bottom
  (Forelands 25.86 / 25.86); the tide undoes any fresh-over-salt layer within hours (slumping ~0.14 m/s vs
  mixing time ~2-3 h for K_z ~0.1 m²/s, assumed). Lateral exchange (fresher west side, the literature's picture)
  needs across-inlet structure the 4 km grid barely has.
- GLORYS is not a target there: its Cook Inlet is stratified (Forelands 22.5 → 29.7; likely tideless — not
  verified). Literature: Forelands ~27, vertically mixed, fresher on the west side; our ~25.9 mixed is closer
  than GLORYS (SKILL.md lesson).
- Open: a spatially varying diffusivity (estuaries high, shelf low) needs a CROCO source edit; constant TNU2 with
  isopycnal direction (now known stable) would separate direction from value in 04b's shelf damage; observations
  (Aug 2022 AOOS CTD casts in lower Cook Inlet / Kachemak) not yet fetched.
