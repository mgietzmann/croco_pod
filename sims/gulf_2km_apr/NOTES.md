# gulf_2km_apr: the 2 km gulf model in April 2022

The 2 km gulf stack (`sims/gulf_2km`, August 2022) rebuilt for April 2022. Asked by the user (2026-12-06,
built autonomously while they were away): "spin up a 2km version in April" with the skills we have.
Same grid, same keys and physics as `gulf_2km` 04b (WENO5, `TS_DIF2` with TNU2 = 0, `TS_MIX_S`, GLS, WET_DRY,
BULK_FLUX + BULK_LW + READ_PATM, M3_FRC_BRY, SPONGE, VADV_ADAPT_IMP, PSOURCE_NCFILE); only dates and input
files change. Folder layout mirrors `sims/gulf_2km`, so the relative paths in the configs are unchanged.

Choices made without the user (to review):
- Year 2022 (same as August).
- Plan as August: 03a no-river 3-day run (wet reference for the carve) → rivers build → 04 full stack,
  3 days, then longer if stable.
- 12 ranks (NP 2 × 6) for every run, also 03a (August 03a used 6; 12 was 1.8× faster in 04a).

## Data (downloaded 2026-12-06)

- GLORYS12 daily 2022-03-31 → 05-02: `data/ocean/gulf_of_alaska/raw/glorys/glorys12_daily_2022-03-31_2022-05-02.nc`
  (`fetch_glorys.py --daily`, log `logs/fetch_glorys_daily_2022-04.log`).
- GloFAS v4 2022-03 → 05: `data/rivers/gulf_of_alaska/glofas_2022-04.ini` (prefix `glofas_v4_spring`, so the
  August files are not concatenated in) → `raw/glofas/glofas_v4_spring_ALL.nc`.
- USGS NWIS daily values 2022-03-25 → 05-08 (same six sites and URL form as August):
  `raw/usgs/dv_000{60,10}_2022-03-25_2022-05-08.json`. Winter gaps (ice):
  - discharge: Copper 15214000 none; Knik 15281000 only from 04-28; Kenai, Matanuska, Little Susitna,
    Willow Creek complete.
  - water temperature: Matanuska 15284000 none; Willow Creek 15294005 03-25..03-30 and 04-25 on (gap);
    Kenai 15266300 (0.9–2.4 °C) and Little Susitna 15290000 (0.6–1.1 °C) complete.
- HRRR-Alaska: `croco-hrrr-ak` on the 2 km grid, 2022-03-31T21 → 05-01T00 →
  `03_atmosphere/hrrr_ak_bulk_2022-03-31T21_2022-05-01T00.nc` (log `make_bulk.log`).

## 01 tides (`01_tides/`)

`tides.ini` = 2 km one with start 2022-04-01, end 2022-05-01. No `ERROR` in the log, no NaN on wet cells.
Elevation amplitude/phase identical to August's file (SSH nodal correction is done in the run,
`TIDES_MAS`); current and potential terms differ (fixed at the start date), as expected.

## 02 initial + boundary (`02_currents/`)

`ibc.ini` + `make_inputs.py` = 2 km ones with April dates (initial 2022-04-01 00:00 = record 1 of the
GLORYS file; boundary over the file range, +12 h shift). All checks passed (`make_inputs.out`): ini T
0.03–7.17 °C, S 18.8–34.7; boundary 33 records.
- Spurious initial currents, same cells as August but bigger: 8 u / 5 v columns over 1 m/s, depth-uniform,
  on h −0.0 to 5 m (Copper flats 60.288N 145.19W: |u| 27.4, |v| 16.1; 59.9N 152.74W: u 12.8, v 9.3 at h 5.0;
  58.27N 154.33W 4.2; Turnagain 60.94N 150.05W 2.0). pytools' `uv_conserv` dividing by a near-zero depth
  (as August, likely). Left as is (August method); 03a ran past them (see Runs).

Lost time (2026-12-06): GLORYS finished 05:10 UTC, but the chained `make_inputs.py` only ran at 13:17: the
wait loop used `pgrep -f "<pattern>"`, which matched its own shell's command line, so it never ended.
HRRR finished 05:35 (3.9 GB, 724 records, no NaN; air temperature −22.6 to 10.1 °C).

## 04 rivers (`04_rivers/`)

`rivers.toml` = the 2 km one (Copper and Susitna deltas, Knik/Matanuska mouths, merge) with April files
and dates, and these changes for the winter gauges (my choice, to review):
- Copper: no gauge (no April discharge record) → GloFAS.
- Knik: no gauge (record starts 04-28) → the Knik mouth gets GloFAS / 2 (croco-rivers' fallback for a
  mouth without a gauge); Matanuska keeps its gauge.
- Temperature: glacial and non-glacial series both Little Susitna (Matanuska has no April record,
  Willow Creek a 3-week gap); own series for Kenai and Little Susitna.

Dry run (`--preview`, wet reference / initial pointed at the August files, scratch only): 527 rivers found
(2,545 m³/s GloFAS), 322 kept by `share` 0.90, 319 sources, 2,229 m³/s (August 13,695 m³/s, 161 sources).
Biggest: Susitna 314 (7-cell delta), Copper 193 (GloFAS, 23-cell delta), R60.175N144.275W 86, Kenai 49
(gauge), Knik + Matanuska 53. River temperatures 0.96–3.64 °C. The 04a param.h has `Msrc` 400.

## Runs

### 03a (`03_atmosphere/03a_atmosphere/`): no rivers, 3 days, dt 60 s, NDTFAST 40, 12 ranks

= 2 km August 03a (cppdefs unchanged) with April dates and files; param.h NP 2 × 6. 2022-04-01 → 04-04.
Purpose: stability at April conditions, and the hourly `croco_surf.nc` for croco-rivers' carve.
Started 13:21 UTC 2026-12-06; first 170 steps clean (KE smoothly down).
Result: `MAIN: DONE`, 3 days (4320 steps), no blow-up. Its `croco_surf.nc` is the wet reference for the carve.

### Spurious initial currents: cause and fix (2026-12-07)

First 04a blew up at step 0 (`STEP2D: BLOW UP`, VMAX 866,733 m/s at (315, 352), Copper delta; log kept as
`04_rivers/04a_rivers/croco_blowup_step0.log`). The carve made the spurious-current cells of 02 (u 27.4,
v 16.1 m/s, until then dry) into 2–4 m deep water; the carved cells got new zeta but kept u, v.

Cause, in croco_pytools `Modules/ibc_tools.py` `get_uv` (`uv_conserv = 1`): the 3D velocity is corrected by
`- vintegr(vel, z_w, ...) / h + velbar_ogcm`, i.e. the column integral (over depth h + zeta) divided by h,
not by h + zeta. Where h ~ 0 the factor (h + zeta)/h blows up: every spurious face is next to such a cell
(h −0.0008, zeta 0.236 → −295 → u 27.4; h 0.0031 → 88 → u 12.8; h −0.021 → −10.7 → u 4.2; h 0.0070 → 29
→ u 1.6). The column at (py j 350, i 314) was −27.41 m/s at every level, while `ubar` there was −0.175.

Fix (user: "do this properly"): step 3 of `02_currents/make_inputs.py`: u ← u − <u> + ubar, v ← v − <v> +
vbar on every column of the initial and boundary files, <.> the true depth-mean (NEW_S_COORD layer shares,
which need no division by depth). Rerun: ini max |u| 27.405 → 0.758, max |v| 16.133 → 0.832 m/s;
boundary u, v changed by ≤ 0.014 m/s. Rivers rebuilt from the fixed initial file (same 319 sources).
The August files (`sims/gulf_2km`, `sims/gulf`) have the same pytools error, smaller; not touched.

### 04a (`04_rivers/04a_rivers/`): full stack, 3 days, dt 60 s, NDTFAST 40, 12 ranks

= 2 km August 04b croco.in, cppdefs.h unchanged, with April dates, HRRR file and `sources_2022-04/` (319
sources, Msrc 400). Started 01:06 UTC 2026-12-07; ~1.3 s/step, ~95 min expected.

### 04a result: `MAIN: DONE`, 3 days, finished 02:42 UTC 2026-12-07 (~95 min)

Checks (`check_sources.py` from `sims/gulf/04_rivers`, base = April 03a → `check_sources.out`, maps
`check_sources_{copper,pws,upper_cook}.png`; salinity minimum `smin.py` → `smin.out`):
- **Salinity**: hourly surface minimum 6.16 (hour 28), no cell below 0 in 72 hours (dry −999 cells left out).
  Daily means over all levels: minimum 15.11, 8.76, 8.12.
- No coastal cell of any source dries (0 sources).
- Freshwater budget (S0 = 33), model / inflow: day 1 0.134 / 0.103 km³ (1.30), day 2 1.51, day 3 1.35;
  since day 1: 1.61 (day 2), 1.36 (day 3). August 2 km 04a: 1.13, 1.06. Not investigated.
- Head-freshening test: 210 of 319 sources flagged (head not ≥ 1 fresher than ambient at hour 71), all
  ≤ 14.6 m³/s, together 695 of 2,229 m³/s. August 2 km: 49 of 155, ≤ 39 m³/s. April sources are mostly
  a few m³/s.
- Maps: plumes faint (April total 2,229 m³/s vs August 13,695); upper Cook Inlet −1 to −2 along the
  west side and Knik/Turnagain after 3 days; a small fresher patch near 60.15N 144.4W (Copper east).

### April spring tides (worked out offline, 2026-12-07)

Tide synthesized from `01_tides/croco_tide_fes2022.nc` (8 constituents, phases relative to 1900-01-01;
`01_tides/springs.py`) checked against 04a sea level at Seldovia: corr 0.991 once the surf time axis
(first record 01:00) is aligned. Daily range (m), FES synthesis:
- Anchorage: Apr 1–4 6.6–6.9; minimum 6.0 (Apr 11); **Apr 17–21 8.7–9.1**; neap 5.4 (Apr 27).
- Seldovia: Apr 1–4 5.0–5.2; **Apr 17–19 7.1–7.4**. Copper flats: Apr 1–4 2.6–2.7; **Apr 17–20 3.7–3.9**.
So the carve's wet reference (03a, Apr 1–4) saw ranges ~70 % of the Apr 17–20 springs.

### 04c (`04_rivers/04c_20days/`): 20 days of 04a, Apr 1 → Apr 21 (overnight, my choice)

User (going to bed): "Feel free to mess around and try to get stuff working". Same build/executable as 04a,
end 2022-04-21 00:00, restart at days 10 and 20 (as August 04c). Chosen to run through the Apr 17–20 springs
on purpose: the open question is whether the Apr 1–4 carve holds there (August 04c: 3 cells < 0 on its
springs). Started 04:07 UTC 2026-12-07; ~10.6 h expected (~14:45 UTC).

### 04c result: `MAIN: DONE`, 20 days (to 2022-04-21), 628 min wall (1.31 s/step), ended 14:36 UTC 2026-12-07

Checks over all 480 hourly surface records (`04c_20days/springs_check.py` → `springs_check.out`):
- **No surface salinity below 0 in any hour**, springs included (dry −999 cells left out). Daily minimum
  6.0–8.2 on days 0–5, 2.2–2.6 on days 8–11, rising to 9.9 by day 19 (springs). Lowest 2.18 at hour 216,
  60.198N 144.259W (h 3.2): the channel head of R60.175N144.275W, the biggest April source (86.1 m³/s).
- **Springs (Apr 17–20) dried 2 source cells briefly**, both carved, both in hours 431–456 (Apr 18–19):
  - Susitna delta 5/7 (44.9 m³/s), coastal cell 61.331N 150.638W: 2 h.
  - Copper delta 18/23 (21.1 m³/s), coastal and head cell 60.414N / 60.450N 145.052W: 1 h.
  No negative salinity near them. August 2 km 04c on its springs: 1 cell dry 4 h, 3 cells < 0 (min −2.27).
- Freshwater budget not done for 04c: `check_sources.py` stops at the base's 72 h (as August 04c).

### 04d (`04_rivers/04d_apr21-30/`): 04c continued, 04-21 → 04-30 23:00 (user, 2026-12-07)

User (off to work): "want to run the rest of the month". Restart from 04c's `croco_rst.nc` (one record,
44670.0 days = 2022-04-21 00:00; `NRREC 1`), same build and binary; DT_RST 24 h (daily, overwritten).
End 04-30 23:00: one HRRR record before the bulk file's last (05-01 00:00), per the skill lesson.
14,340 steps. First step KE 4.694369153E-03 = 04c's last (4.694369154E-03). Started 16:46 UTC; ~5.2 h
expected (~21:55 UTC).

04d result: `MAIN: DONE`, to 04-30 23:00, 313.5 min wall (31.4 min per model day); ended 21:59 UTC.
`springs_check.py` (labels shifted to Apr 21) → `springs_check.out`, 239 hourly records:
- No surface salinity below 0 in any hour. Daily minimum 5.1–11.4 (lowest Apr 30).
- One source cell dried: Susitna delta 5/7 coastal cell (61.331N 150.638W), 1 h (hour 238, Apr 30 ~23:00).
So the month Apr 1 → Apr 30 23:00 (04c + 04d) has no negative surface salinity in any hour.

## Analysis: Cook Inlet surface currents (agreed with the user, 2026-12-07)

Data: hourly `croco_surf.nc` of 04c + 04d, 2022-04-01 01:00 → 04-30 23:00 (719 h, continuous). Grid angle 0,
so u = east, v = north. Faces next to a dry cell (surface salt −999) are left out hour by hour.
Tide removal: a low-pass filter (user: "I really like the idea of using a low pass filter"), Godin
24-24-25 h (three running means; loses 35 h at each end), not single 25 h means (they leak S2 and the
diurnals). Harmonic fit (`utide`) at the points only (too slow per cell). These are Eulerian means (at fixed
points); in upper Cook Inlet they differ from where the water goes (Stokes drift, drying flats).

Agreed outputs (`analysis/cook_currents.py` → `analysis/`):
1. Tidal strength: maps of maximum hourly surface speed, springs (Apr 17–20) and neaps (Apr 9–12).
2. Points (Forelands, off Anchorage, mid-inlet, Kennedy Entrance): hourly surface speed and the
   Godin-filtered u, v through the month; `utide` M2, S2, N2, K1, O1 current ellipses (major axis).
   Numbers: peak speed at springs and at neaps; month-mean drift speed and direction, plain mean vs Godin
   vs utide mean.
3. Drift map: month-mean surface current with arrows (plain mean; the points show whether Godin / utide
   agree).
4. Movies: hourly surface speed + arrows over 2 days at springs (Apr 18–19); Godin-filtered drift over
   the month.

### Results (2026-12-08)

`analysis/cook_currents.py` → `cook_currents.txt`, `cook_tidal_speed.png`, `cook_points.png`,
`cook_drift_mean.png`, `cook_springs_hourly.mp4`, `cook_drift_godin.mp4`. Fixed on the way: utide needs
`epoch` (without it the fit gave ~1e10 m/s); dry faces are written as ±999 in u, v too (they made the
coastline look like 3.5 m/s until dropped).

| Point (deepest wet cell near target) | h [m] | peak speed springs / neaps [m/s] | M2 major axis [m/s] | month-mean drift plain / Godin / utide [m/s, towards deg] |
|---|---|---|---|---|
| Off Anchorage 61.205N 150.121W | 13.6 | 2.56 / 1.60 | 1.48 | 0.238 @243 / 0.231 @242 / 0.236 @243 |
| Forelands 60.755N 151.534W | 36.0 | 4.04 / 2.52 | 2.72 | 0.264 @321 / 0.266 @323 / 0.267 @322 |
| Mid-inlet 60.216N 151.948W | 61.3 | 2.83 / 1.35 | 1.48 | 0.277 @205 / 0.278 @204 / 0.272 @205 |
| Kennedy Entrance 59.064N 151.983W | 194.7 | 1.89 / 0.92 | 0.73 | 0.392 @298 / 0.375 @298 / 0.392 @298 |

- The three ways of removing the tide agree within 0.02 m/s and 2° at every point.
- Ellipses (utide, major / minor, all points): M2 dominates, S2 ≈ 0.35–0.55 × M2, K1 and O1 ≤ 0.31 m/s;
  ellipses are nearly flat (minor ≤ 0.18 m/s), i.e. the tide flows back and forth along the channel.
- Maps: max speed at springs ~3–4 m/s from the Forelands up the inlet (neaps ~2–2.5); month-mean drift
  strongest (≥ 0.5 m/s) in the channel west of the Forelands and in narrow upper-inlet channels (Knik and
  Turnagain mouths: Eulerian means next to drying flats, see the caveat above); westward along Kennedy
  Entrance.

## Analysis: where does tidal mixing to the bottom stop? (agreed with the user, 2026-12-08)

User: "where does the tidal mixing to the bottom stop, i.e. where do we see a gradient in T/S?"
Data: daily averages of 04c + 04d (Apr 1–29, 29 days; Apr 30 is not a full day) for T, S; hourly ubar,
vbar of the history files for the tidal current. Script `analysis/cook_stratification.py`.

1. Maps of surface − bottom ΔS, ΔT, Δσ (density, UNESCO 1981 at p = 0, as `coastal_current.py`): month
   mean, springs (Apr 17–20), neaps (Apr 9–12).
2. Simpson–Hunter: log10(h/U³), U³ = (3π/4)·⟨|ū|³⟩ over the month (⟨|ū|³⟩ of a single constituent of
   amplitude U is 4U³/3π), contour 2.7 (the classic mixed/stratified boundary) drawn on the Δσ maps.
3. Sections of S and T vs depth: along the deep channel Anchorage → Forelands → Kennedy Entrance; across
   the inlet at the Forelands (60.75N), 60.0N and 59.6N. Month mean, springs, neaps.
Numbers: along the channel, where Δσ first exceeds 0.5 kg/m³ going seaward (springs, neaps, month), and
where log10(h/U³) crosses 2.7 on the same line.

### Results (2026-12-08)

`analysis/cook_stratification.py` → `cook_stratification.txt`, `cook_strat_maps.png`, `cook_strat_sections.png`.
- Along the channel (Anchorage → Kennedy Entrance, 334 km), bottom − surface σ stays ≤ 0.15 kg/m³ to
  300 km in every period (month / neaps / springs). It first exceeds 0.5 at 324–326 km (59.10–59.12N
  152.02W, h 156–181 m): month max 0.61, neaps 0.82, springs 0.57 kg/m³. Bottom − surface S there 0.45.
- log10(h/U³) along the channel: −0.1 to 1.2 in the upper and mid inlet, 1.5–1.9 at 260–300 km, 2.37 at
  322 km; it does not reach 2.7 on the line. On the maps the 2.7 contour lies south of ~59.3N (lower inlet
  mouth, Kamishak side, Kachemak Bay); the stratified water (σ difference ≳ 0.5) is on its high side, outside
  the inlet: the shelf east of 151W and the area south of Kennedy Entrance.
- Sections: isohalines and isotherms vertical across 60.75N and 59.6N at neaps and springs. At 60.0N, neaps,
  a small T dome (warmer in the middle, ~0.25–0.5 °C) and S ~0.3 higher at depth in the central channel;
  gone at springs.
- T: in the inlet surface − bottom within ±0.1 °C. South of ~59.3N at neaps the surface is up to 1 °C
  colder than the bottom (salinity keeps it stable).
- Extra: single bright cells at river mouths (e.g. Susitna delta 61.3N 150.6W) are local stratification at
  sources.

### Whole grid (`cook_stratification.py --whole`, user 2026-12-08) → `gulf_strat_maps.png`, `gulf_stratification.txt`

Same maps over the whole grid, **shelf only (h ≤ 200 m)**: deeper, "surface − bottom" compares the surface
with the deep ocean and says nothing about tidal mixing. 33,732 shelf cells (dry ≤ 10 % of hours), 27 % on
the mixed side of log10(h/U³) = 2.7.

| Share with bottom − surface σ > 0.5 kg/m³ | all shelf | log10(h/U³) < 2.7 | ≥ 2.7 |
|---|---|---|---|
| month Apr 1–29 | 36.8 % | 4.2 % | 48.8 % |
| neaps Apr 9–12 | 38.4 % | 7.7 % | 49.7 % |
| springs Apr 17–20 | 38.0 % | 3.4 % | 50.7 % |

- Mixed (inside the 2.7 contour): Cook Inlet, Shelikof Strait's west side and the shallows SW of Kodiak,
  closed patches on the banks NE and E of Kodiak, a patch off the Copper delta.
- Stratified: Prince William Sound (σ difference 1–2, its fjords), the Kenai and Copper shelf, the outer
  shelf; surface colder than bottom over much of the Kodiak shelf, most at neaps (salinity keeps it stable).
- About half of the high-SH shelf is still mixed in April (not looked into).

## Analysis: bathymetry and stratification on the shelf (user, 2026-12-08)

User: is the stratification over the "underwater plains" of the shelf? Plan agreed ("go for it"): for every
shelf cell (h <= 200 m, as `--whole`) depth, slope, a trough index (h minus its 12.5 km Gaussian mean over
water; > 0 trough, < 0 bank) and a plain mask (slope < 1 m/km, 50-150 m); share with bottom - surface
sigma > 0.5 binned by each, also within Simpson-Hunter classes and with depth held fixed.
`analysis/shelf_bathymetry.py` -> `shelf_bathymetry.txt`, `shelf_bathymetry_maps.png`, `shelf_bathymetry_bins.png`.

Results (month; neaps and springs alike):
- **Depth is the control, with a step at ~100 m.** Share stratified by depth: 0-100 m 3-9 %, 100-125 m 57 %,
  125-150 m 79 %, 175-200 m 97 %. Even where log10(h/U^3) >= 3.2 (weak tides), cells shallower than 100 m
  are only 10-15 % stratified. That is most of "half of the high-SH shelf is still mixed" above.
- **The same step is in the Apr 1 initial state (GLORYS)**: 0-100 m 5-14 % stratified, 100-125 m 36 %,
  175-200 m 85 %. So the well-mixed upper ~100 m is the winter mixed layer inherited from GLORYS (wind +
  convection, not tides); the model month keeps it on the banks and sharpens the stratification below it.
- **Plains behave like their depth**: 1-9 % stratified at 50-100 m, 76-94 % at 100-150 m. 1,915 cells (6 %
  of the shelf) qualify; on the maps they are the flat tops of the Kodiak and Kenai banks and the floor
  of the Copper shelf basin.
- **Troughs**: on the whole shelf 58 % stratified vs 30 % for banks, but that is depth; at fixed depth
  troughs are *less* stratified than "banks" (125-150 m: 52 % vs 99 %). Caveat: the trough index is
  confounded at the shelf break (the smoothing includes the deep ocean, so outer-shelf cells read as
  banks); the "bank" columns at 100-200 m are mostly the outer shelf.
- Slope: share stratified rises with slope only through the steepest bin (> 16 m/km, 65 %): the shelf
  break and trough walls, i.e. depth again.

## Drafts for the user's review (not applied)

### Skill lesson (croco SKILL.md "Lessons learned"), proposed wording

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

### Tool candidate: `croco-ibc-fix` (or a step in an alligator ini/bry builder)

Second use of `make_inputs.py` (gulf_2km and gulf_2km_apr): run make_ini/make_bry from `$PYTOOLS_DIR/prepro`,
fail on `ERROR`/`Traceback` in the logs despite exit 0, shift daily boundary times +12 h, the depth-mean fix
above, NaN/fill checks on wet cells and open edges. Would need a spec in `alligator/design/` first.

### Rivers guide addition (2.3 carve), proposed

Before a run longer than the wet reference, find the spring tides offline from the tide file
(`sims/gulf_2km_apr/01_tides/springs.py`: synthesis of the FES constituents, checked against model sea
level) and compare the reference's daily range with the run's largest.

## v2: freezing-point SEA_ICE_NOFLUX + hourly 3D currents (04e_month_v2)

User, 2026-12-11: rerun April with hourly 3D u, v, and "make it consistent" with March and November v2, that is, with the freezing-point patch.

- **Why the patch matters here.** The original April (04c + 04d, surface hourly, wet cells) reached a surface Tmin of -2.68 C with min(T - Tf) -1.59. 14 cells were ever below Tf - 0.05 and 2 cells were ever at or below -1.8, all in 04c (Apr 1-21). 04d's Tmin was 0.08.
- **No pocket merge.** The April grid (sources_2022-04) never had the dead-end cell at (368, 220), and April did not blow up, so the sources are unchanged.
- **Build and run.** It reuses November 04d's patched binary: cppdefs.h is identical, and param.h differs only in Msrc (500 vs April's 400), which is ample for 319 sources.
- `croco.in` is 04c's with:
  - end date 2022-04-30 23:00, one run for the whole month instead of 04c + 04d;
  - DT_RST 24;
  - U and V on in the hourly history (about 36 GB for the month);
  - title "04e".
- Only 12 cores, so it is queued: a background job starts it once March 04d_month_v2 ends with `MAIN: DONE`, about midday UTC 2026-12-12. It does not start if March fails.
- Correction: the queue job did not start April. Its multi-line script was joined into one line, which broke the loops, and its own command line matched its process check. It was killed, and 04e was started by hand at 2026-12-12 15:15 UTC, one minute after March ended. The log shows SEA_ICE_NOFLUX. Expected wall time is about 20 h, like March v2.

### 04e_month_v2 result

- `MAIN: DONE` at Apr 30 23:00 (943.7 min wall, 15.7 h), no blow-up. The history file is 54 GB with hourly 3D u, v.
- `04_rivers/month_checks_v2.py` → `month_checks_v2.txt`:
  - surface Tmin -1.67 (Apr 8), was -2.68 in 04c;
  - min(T - Tf) -0.78 (Apr 8);
  - no cell ever at or below -1.8 (2 before);
  - at most 3 cells below Tf in an hour;
  - surface S min 2.18;
  - no S < 0;
  - SST mean 4.08 (Apr 1) → 5.12 (Apr 30).
- Month-mean SST against the original 04c + 04d (719 matching hourly records, 04d's from after 04c's last): median difference 0.000, 1st-99th percentile -0.00 to 0.00, max |difference| 0.06 C. The April analyses (temperature maps, stratification, currents) do not depend on which run is used.

## Cleanup (2026-12-17, user: clean up what the new runs replaced)
Deleted the output .nc of 04c_20days and 04d_apr21-30 (v1, replaced by 04e_month_v2). The v1 numbers stay in this file.
