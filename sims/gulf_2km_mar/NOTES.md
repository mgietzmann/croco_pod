# gulf_2km_mar: the 2 km gulf model in March 2022

The 2 km gulf stack rebuilt for March 2022, filling out the months around the April Chinook tag deployment
(`sims/gulf_2km_apr`). Asked by the user 2026-12-08. Same grid, keys and physics as `gulf_2km_apr` 04a;
only dates and input files change. Layout mirrors `gulf_2km_apr`, so relative paths in the configs carry over.

Plan (as April): 01 tides, 02 initial + boundary (`croco-ibc`), HRRR forcing, 03a no-river 3-day run
(wet reference for the carve), rivers, 04 full stack 3 days, then the rest of the month.

Known limitation (discussed with the user 2026-12-08): CROCO 2.1.3 has no sea-ice model. The only ice option
is `SEA_ICE_NOFLUX` (zero surface heat flux and shortwave where surface T <= -1.8 C), undefined in our
configs as in April. Upper Cook Inlet usually has ice in March, so the model gets open-water cooling and full
wind stress there. Decision: run as April, check whether any cells reach -1.8 C, and decide on the key then.

## Data (downloaded 2026-12-08)

- USGS NWIS daily values 2022-02-22 -> 04-08 (same six sites and query as April):
  `data/rivers/gulf_of_alaska/raw/usgs/dv_000{60,10}_2022-02-22_2022-04-08.json`.
  - discharge: Kenai, Matanuska, Little Susitna, Willow Creek complete (46 days); Copper 15214000 and
    Knik 15281000 none (ice), as April.
  - water temperature: Kenai, Little Susitna complete; Willow Creek to 03-30; Matanuska none.
- GloFAS v4: March is already in `raw/glofas/glofas_v4_spring_ALL.nc` (months 3-5, from the April build).
- GLORYS12 daily 2022-02-28 -> 04-02: `fetch_glorys.py --daily` (log `logs/fetch_glorys_daily_2022-03.log`).
- HRRR-Alaska: `croco-hrrr-ak` on the 2 km grid, 2022-02-28T21 -> 04-01T00 ->
  `03_atmosphere/hrrr_ak_bulk_2022-02-28T21_2022-04-01T00.nc` (log `make_bulk.log`).

## 01 tides (`01_tides/`)

`tides.ini` = April's with start 2022-03-01, end 2022-04-01. No error in `make_tides.log`.

Spring tides (`springs.py` -> `springs.out`, daily range from the FES synthesis, m):
- Anchorage: Mar 1-3 7.9-8.1; neap 5.4 (Mar 10-11); max 8.3 (Mar 20-21).
- Seldovia: Mar 1-3 6.0-6.6; neap 3.3 (Mar 9-10); max 6.6 (Mar 1, 18).
- Cordova flats: Mar 1-3 3.2-3.7 (the month's max on Mar 1); neap 1.9.
So a 03a over Mar 1-4 sees ~97 % of the month's largest range (April's 03a saw ~70 %); no separate
springs run is needed for the carve's wet reference.

## 02 initial + boundary (`02_currents/`)

`ibc.ini` = April's with March dates (initial 2022-03-01 00:00 = record 1 of the GLORYS file); built with
`croco-ibc ibc.ini` -> `croco_ibc.out`, all checks ok. Boundary 35 records. Depth-mean fix: ini max |u|
2.892 -> 1.082, |v| 2.103 -> 0.671 m/s; boundary changes <= 0.032 m/s. The remaining 1.08 m/s is near-surface
(level 38) on h 246 m at 59.30N 146.40W, not a shallow-cell artefact.
Ini T -1.798 to 7.548, S 18.2 to 34.7.

Cold start: 2,219 wet surface cells start below 0 C, all in Cook Inlet (58.9-61.5N); 229 below -1.5.
Coldest -1.798 at 58.97N 153.36W (Kamishak Bay), S 28.2, where the freezing point is ~ -1.5 C: GLORYS
(which has sea ice) gives under-ice water. Note for the ice question: `SEA_ICE_NOFLUX`'s threshold is a
fixed -1.8 C, not the salinity-dependent freezing point, so in brackish water it would barely switch on.

## 03 atmosphere (`03_atmosphere/`)

HRRR bulk file: 748 hourly records, no NaN; tair -25.2 to 8.2 C (April -22.6 to 10.1), winds to 28 m/s.

### 03a (`03_atmosphere/03a_atmosphere/`): no rivers, 3 days, dt 60 s, NDTFAST 40, 12 ranks

= April 03a (cppdefs.h, param.h, jobcomp identical) with March dates and files; 2022-03-01 -> 03-04.
Started ~15:17 UTC 2026-12-08. Result: `MAIN: DONE`, 3 days (4320 steps) in 94.5 min, no blow-up.

Sub-freezing surface water (wet cells, mask and h + zeta > 0.2 m; freezing point ~ -0.054 S):
hour 1: 691 cells (at most 0.31 C below), hour 24: 20 (1.10 C below, min T -2.37 at 60.95N 149.50W, S 23.6),
hour 48: 17, hour 72: 10; all in Cook Inlet. Cells <= -1.8 C (the `SEA_ICE_NOFLUX` threshold): 0-3.
So GLORYS's under-ice water mixes away in the first day, and HRRR's cold air keeps only a handful of
upper-inlet cells below freezing. Not acted on; to watch in the longer runs.

## 04 rivers (`04_rivers/`)

GloFAS: the spring file starts 03-01 but `start` is the day before the run, so Feb-Apr was downloaded
(`data/rivers/gulf_of_alaska/glofas_2022-03.ini`, prefix `glofas_v4_winter`, 89 days 02-02 -> 05-01).
`rivers.toml` = April's with March dates and files; same winter-gauge choices (no Copper or Knik gauge,
Knik mouth = GloFAS / 2; temperature from Little Susitna for glacial and non-glacial; Willow Creek's record
ends 03-30 and is not used, as in April).

`croco-rivers rivers.toml sources_2022-03` (log `croco_rivers.log`): 680 rivers found (2,704 m3/s GloFAS),
448 kept, **430 sources, 2,342 m3/s** (April 319, 2,229), 129 carved, 49 short channels.
Initial file: S = 0 only on land (wet min 18.31), as April; max |u| 1.082 (the fixed initial).

### 04a (`04_rivers/04a_rivers/`): full stack, 3 days, 12 ranks

= April 04a (cppdefs.h, jobcomp identical) with March dates, HRRR file and `sources_2022-03/`.
param.h: `Msrc` 400 -> 500 (430 sources; array size only). Started 16:51 UTC 2026-12-08.

### 04a result: `MAIN: DONE`, 3 days, 94 min (finished ~18:25 UTC 2026-12-08)

Checks as April (`sims/gulf/04_rivers/check_sources.py . ../../03_atmosphere/03a_atmosphere ../sources_2022-03`
-> `check_sources.out`/`.txt`, maps `check_sources_*.png`; `smin.py` -> `smin.out`):
- **Salinity**: hourly surface minimum 3.59 (hour 29), no cell below 0 in 72 hours. Daily means over all
  levels: minimum 10.31, 4.71, 8.27.
- No coastal cell of any source dries.
- Freshwater budget (S0 = 33), model / inflow: day 1 0.147 / 0.120 km3 (1.22), day 2 1.40, day 3 1.47;
  since day 1: 1.49, 1.53. April 1.30-1.61, August 1.06-1.13. Same unexplained excess as April; not investigated.
- Head-freshening test: 340 of 430 flagged, 1,080 of 2,342 m3/s; 47 over 5 m3/s, 8 over 10, largest
  R60.875N148.975W 23.0 (April: 210 of 319, 695 m3/s, all <= 14.6).
- Maps: plumes faint (as April); upper Cook Inlet run - base within about -1 after 3 days.
- Sub-freezing surface water (as 03a): hour 1 779 cells, hour 24 47 (7 at <= -1.8, min -2.35),
  hour 48 18, hour 72 none (min T -1.25).

### 04b (`04_rivers/04b_month/`): the month, Mar 1 -> Mar 31 23:00, 12 ranks (user, 2026-12-08)

User approved a 28-day restart from Mar 4; 04a wrote no restart (NRST 14400 steps > its run), so 04b reruns
from the Mar 1 initial instead, as April's 04c did (3 extra model days, one continuous month).
= 04a (same build, binary copied) with end 03-31 23:00 (one HRRR record before the bulk file's last, per the
skill lesson) and DT_RST 24 h (daily restart, so a crash can be resumed). Step 60 KE 1.858751524E-03 = 04a's.
Started 00:32 UTC 2026-12-09; ~31 min per model day (April 04d) -> ~16 h, about 16:30 UTC.

## 04b blow-up and 04c continuation (2026-12-09)

04b (the month from Mar 1) blew up at step 22536, 2022-03-16 ~15:30, after 495 min:
`STEP2D: BLOW UP`, VMAX 162 m/s at (i, j) = (220, 370), 60.648N 148.431W, h 9.7 m, a small pocket in western
Prince William Sound. Next to it are cells opened by the river build (h 3.1 m and 5.6 m, not in the 00 grid) and
several small sources (1.5-3.3 m3/s; ranks 161, 290, 301, 360, 371).
At the last hourly output (15:00) nothing was unusual there: |u|, |v| < 0.4 m/s, depth of the 3.1 m cells 2.4 m
(minimum over the run 0.61 m), T 1.7-2.7 C, S 28.4-29.9. River flows and HRRR fields at that time were ordinary.

Diagnostic rerun `04_rivers/04b_diag` (04b binary and settings, from the 04b restart at Mar 16 00:00, output every
3 min, to 16:00): `MAIN: DONE`, no blow-up. Near the cell |ubar|, |vbar| <= 0.11 m/s through 15:00-16:00.
The restart is not bit-exact (kinetic energy differs in the 6th digit), so the blow-up does not reproduce.
No change to bathymetry or sources made. 04b restart kept as `04b_month/croco_rst_2022-03-16.nc`.

`04_rivers/04c_mar16-31`: 04b settings, initial = that restart, Mar 16 00:00 -> Mar 31 23:00. Started ~09:15 UTC
2026-12-09. Month = 04b to Mar 16 00:00 (its later records overlap) + 04c.

04c result: `MAIN: DONE` at 2022-03-31 22:59, no blow-up, 510 min (finished ~17:43 UTC 2026-12-09).

## Month checks (04b to Mar 16 00:00 + 04c)

`04_rivers/month_checks.py` -> `04_rivers/month_checks.txt` (per day; hourly surface output and daily averages).
- Salinity: no S < 0 in any hour. Surface minimum 1.6-7.2 by day (lowest Mar 8, 1.63); all-level daily-average
  minimum 2.1-10.5.
- Surface T: wet-cell mean rises 3.83 (Mar 1) -> 4.14 C (Mar 31); maximum 5.3-7.0 C.
- Below freezing (no sea-ice model, SEA_ICE_NOFLUX not defined): the cells inherited from GLORYS warm within
  2 days (Mar 1: 992 surface cells below the freezing point -0.054 S; Mar 4: 7). Then each cold spell cools the
  shallow, fresh water of upper Cook Inlet (north of ~60.9N, h 7-10 m) past freezing with nothing to stop it:
  Mar 7-8 (to -3.4 C) and Mar 14-16 (surface minimum -5.2 C on Mar 15, daily average to -4.4 C; up to 424
  cells below the freezing point, 176 at <= -1.8 C). HRRR air over upper Cook Inlet (wet cells north of
  60.8N): daily mean -5.6 C Mar 14 and -7.6 C Mar 15, minimum -11.1 C. 410 cells are at or below -1.8 C in
  some hour, the most 132 h (60.92N 150.22W). After Mar 24 no cell is below -1.8 C.
  Real water would freeze at about -0.1 to -0.4 C at these salinities and form ice, so these temperatures
  are not physical: the upper-inlet water in March is too cold, and too dense, during and after cold spells.

**Open, for review by the user (2026-12-09):** the sub-freezing water in upper Cook Inlet is not fixed. Proposed:
patch `SEA_ICE_NOFLUX` (`get_vbc.F:296`, `bulk_flux.F:681`; threshold fixed at -1.8 C) to the salinity-dependent
freezing point -0.054 S, define it, and rerun March (~16 h). Alternative: keep this March and flag upper Cook Inlet
for Mar 7-24. User: leave it until they have time to review. Any month with cold air over the upper inlet
(November-April) has the same problem.

`04b_diag/croco_his.nc` (8.5 GB, 3-min output) deleted on the user's go-ahead; its log and surface file are kept.

Update 2026-12-10: November's 04b blew up at the same cell (220, 370), so this is a weak spot, not a one-off.
See `sims/gulf_2km_nov/NOTES.md` (04b blow-up) for the pocket and a proposed fix.

## v2: pocket merge + freezing-point SEA_ICE_NOFLUX + hourly 3D currents (04d_month_v2)

User, 2026-12-11: rerun March (and April) with hourly 3D u, v. The rerun also carries the two November v2 fixes (see ../gulf_2km_nov/NOTES.md, "v2").

- **Hourly currents.** No earlier month saved hourly u, v at depth: the 3D u and v were in the daily averages only. The hourly history had zeta, ubar, vbar and omega. 04d turns on U and V in `primary_history_fields`, which adds about 48 MB an hour (about 36 GB for the month); omega is kept.
- **Pocket merge.** `rivers.toml` v2 (v1 kept as `rivers_v1.toml`) merges R60.625N148.425W into R60.575N148.425W, as in November. `croco-rivers rivers.toml sources_2022-03b` (log `croco_rivers_v2.log`) gives 429 sources (430 before), 2,342 m3/s. 7 grid cells differ from sources_2022-03:
  - closed: the 3.1 m dead-end cells (368, 220) and (368, 221), and also (366, 221) and (369, 223);
  - opened: (367, 220) and (367, 221), both at 62.2 m (the merged source's channel);
  - opened: (368, 222) at 5.6 m. This is because the neighbour R60.625N148.375W (1.6 m3/s) was re-routed: its source is now at Isrc 222, Jsrc 368, Dsrc 1, where it was (224, 369, Dsrc 0). That leaves a 5.6 m dead-end cell, comparable to the ~180 shallow opened cells found in November. It is accepted; if a blow-up occurs there, the plan is a restart (as November 04e).
- **Freezing patch.** The build is the same as November 04d: cppdefs.h and param.h are identical between the months (diffed), so 04d reuses November 04d's `croco` binary, patched `get_vbc.F`/`bulk_flux.F` and cppdefs.h. The log shows SEA_ICE_NOFLUX.
- `croco.in` is 04b's with sources_2022-03b (grid, ini, runoff, 429-source block), U V T in the history fields and title "04d". It runs Mar 1 -> Mar 31 23:00 with DT_RST 24.
- It was started 2026-12-11 about 18:57 UTC. The first history record has u, v (40, 430, 349/350).

### 04d_month_v2 result

- `MAIN: DONE` at Mar 31 23:00 in one run, no blow-up: it passed the old 04b blow-up time (Mar 16 ~15:30) and the new 5.6 m cell at (368, 222). Wall time was 1217 min (20.3 h); hourly 3D u, v writes make it slower than the ~16 h before. The history file is 55 GB.
- `04_rivers/month_checks_v2.py` → `month_checks_v2.txt` (04d only; adds min(T - Tf)).

| measure | v1 (04b + 04c) | v2 (04d) |
|---|---|---|
| Surface T min | -5.2 (Mar 15) | -2.48 (Mar 15) |
| Cells ever <= -1.8 | 410 | 15 (at most 6 h each; upper Cook Inlet, h 5-10 m) |
| Max cells <= -1.8 in an hour | 176 (Mar 15) | 7 (Mar 14-15) |
| Surface min(T - Tf) | not computed | -1.06 (Mar 15) |
| SST mean Mar 1 / Mar 31 | 3.83 / 4.14 | 3.83 / 4.14 |
| Surface S min | 1.63 | 1.63 |
| Cells with S < 0 | 0 | 0 |

- The remaining undershoot comes in the cold snaps (Mar 1, 7, 14-15): up to 290 cells below Tf in an hour, mostly by tenths of a degree. As in November, only the surface flux is clamped; cold river water and mixing are not.

## Cleanup (2026-12-17, user: clean up what the new runs replaced)
Deleted the output .nc of 04b_month and 04c_mar16-31 (v1, replaced by 04d_month_v2). The v1 numbers stay in month_checks.txt and this file.
