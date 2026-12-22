# gulf_2km_nov: the 2 km gulf model in November 2022

The 2 km gulf stack rebuilt for November 2022, continuing to fill out the months around the April Chinook tag
deployment (`sims/gulf_2km_apr`). Asked by the user 2026-12-09, while March's sea-ice question waits for
their review (`sims/gulf_2km_mar/NOTES.md`, "Open, for review"). Same grid, keys and physics as
`gulf_2km_mar` 04b; only dates and input files change. Layout mirrors `gulf_2km_mar`, so relative paths in the
configs carry over.

Plan (as March): 01 tides, data, 02 initial + boundary (`croco-ibc`), HRRR forcing, 03a no-river 3-day run
(wet reference for the carve), rivers, 04a full stack 3 days, then the month (with a daily restart).

Known limitation, as March: no sea-ice model. Cold air over upper Cook Inlet in November can cool its shallow,
fresh water past freezing (March reached -5.2 C). Check the same way (`month_checks.py`).

## Set up (2026-12-09)

- `00_grid_rest/croco_grd.nc`: copy of March's (= April's) grid; copies in 01, 02, 03.
- `01_tides/tides.ini`: March's with start 2022-11-01, end 2022-12-01. Built; no error in `make_tides.log`.
- `02_currents/ibc.ini`: March's with November dates; initial 2022-11-01 00:00 = record 1 of
  `glorys12_daily_2022-10-31_2022-12-02.nc` (not downloaded yet).
- `data/rivers/gulf_of_alaska/glofas_2022-11.ini`: months 10-12, prefix `glofas_v4_autumn`.

## 01 tides (`01_tides/`)

Spring tides (`springs.py` -> `springs.out`, daily range from the FES synthesis, m):
- Anchorage: Nov 1 7.2, neap 5.1 (Nov 5), 8.2 (Nov 12), neap 5.0 (Nov 19), max 10.2 (Nov 26).
- Seldovia: Nov 1 5.0; max 8.4 (Nov 25-26).
- Cordova flats: Nov 1 2.8; max 4.6 (Nov 25).
The Nov 24-27 springs are the biggest of the four months built so far (Anchorage max: March 8.3, April 9.1).
A 03a over Nov 1-4 would see only ~70 % of that range (Anchorage 7.2 / 10.2), so the carve's wet reference
needs a look at the late-month springs (April checked its springs in 04c; see `gulf_2km_apr/NOTES.md`).

## Data (user go-ahead 2026-12-09, "Go for it!"; 02:33-03:03 UTC 2026-12-10, all exit 0)

- USGS NWIS daily values 2022-10-25 -> 12-08, same six sites and parameters:
  `data/rivers/gulf_of_alaska/raw/usgs/dv_000{60,10}_2022-10-25_2022-12-08.json`.
  - discharge: Kenai, Matanuska, Little Susitna, Willow Creek complete (45 days); Copper 15214000 to 11-17
    (24 days, then ice); Knik 15281000 none.
  - water temperature: Kenai, Little Susitna, Willow Creek complete; Matanuska to 11-15.
- GloFAS v4 months 10-12 (`glofas_2022-11.ini`, log `logs/glofas_2022-10_12.log`) -> `raw/glofas/glofas_v4_autumn_ALL.nc`.
- GLORYS12 daily 2022-10-31 -> 12-02 (`fetch_glorys.py --daily`, log `logs/fetch_glorys_daily_2022-11.log`) -> `raw/glorys/glorys12_daily_2022-10-31_2022-12-02.nc`.
- HRRR-Alaska 2022-10-31T21 -> 2022-12-01T00 (`croco-hrrr-ak` -> `03_atmosphere/hrrr_ak_bulk_2022-10-31T21_2022-12-01T00.nc`, log `make_bulk.log`): 724 hourly records, no NaN; tair -22.8 to 10.4 C, winds to 35.7 m/s.

## 02 initial + boundary (`02_currents/`)

`croco-ibc ibc.ini` -> `croco_ibc.out`: make_ini and make_bry ok. Boundary 33 records. Depth-mean fix: ini max
|u| 6.650 -> 0.810, |v| 3.425 -> 0.630 m/s (bigger before the fix than March's 2.892); boundary changes
<= 0.034 m/s. The remaining 0.81 m/s is at the surface (level 39) on h 133 m at 59.71N 144.59W (off Kayak Island).
Ini T 1.07 to 11.17 (surface minimum 1.27, no sub-freezing water), S 14.6 to 34.7.

## 03a (`03_atmosphere/03a_atmosphere/`): no rivers, 3 days, dt 60 s, NDTFAST 40, 12 ranks

= March 03a (same binary, cppdefs.h, param.h) with November dates and files; 2022-11-01 -> 11-04.
Started ~03:10 UTC 2026-12-10. Result: `MAIN: DONE`, 3 days in 93.8 min, no blow-up.
Surface (12-hourly): one or two cells below 0 C at hours 12 and 24 (minimum -4.78 C at hour 12, a single cell),
none after; S minimum 14.6.

## 04 rivers (`04_rivers/`)

Wet reference for the carve: the 03a (Nov 1-4) sees ~70 % of the Nov 24-27 spring range at Anchorage, the same
share as April's 03a against its springs. Following April: carve from the 03a and check the springs in the
month run (drying, S < 0 near the sources).

`rivers.toml` = March's with November dates and files. Gauges: Kenai and Matanuska discharge (complete).
No Copper gauge: its record ends 11-17 and croco-rivers needs a gauge to cover the whole run (it holds a
series' end value for at most `extend_days` = 2), so the Copper is GloFAS, as March. Knik = GloFAS / 2 (no
record). Temperature: glacial = Little Susitna (Matanuska ends 11-15), non-glacial = Willow Creek (complete;
August's choice; March and April used Little Susitna because Willow had gaps).

`croco-rivers rivers.toml sources_2022-11` (log `croco_rivers.log`): 771 GloFAS rivers in the box (4,953 m3/s),
403 kept by the 90 % share, 388 sources, 4,408 m3/s (March 430 sources, 2,342 m3/s: autumn rain), 36 short
channels, 116 carved.

### 04a (`04_rivers/04a_rivers/`): full stack, 3 days

= March 04a (same binary, Msrc 500) with November dates, grid, initial, forcing and the 388-source block
(`../sources_2022-11/croco_runoff.nc`). Started ~05:05 UTC 2026-12-10.
Result: `MAIN: DONE`, 3 days in 94.1 min, no blow-up.

Checks as March (`sims/gulf/04_rivers/check_sources.py . ../../03_atmosphere/03a_atmosphere ../sources_2022-11`
-> `check_sources.out`/`.txt`, maps `check_sources_*.png`; `smin.py` -> `smin.out`):
- **Salinity**: hourly surface minimum 2.12 (hour 71), no cell below 0 in 72 hours. Daily means over all
  levels: minimum 9.33, 7.32, 6.00.
- No coastal cell of any source dries.
- Freshwater budget (S0 = 33), model / inflow: day 1 1.29, day 2 1.12, day 3 1.15; since day 1: 1.03, 1.12
  (March 1.49-1.53, April 1.30-1.61, August 1.06-1.13).
- Head-freshening test: 274 of 388 flagged, 1,216 of 4,408 m3/s; 22 over 10 m3/s, largest R60.875N148.975W
  40.0 (the same river was March's largest flagged, 23.0).
- Head sea-level maxima up to 5.2 m in upper Cook Inlet (Nov 1-3 range 5.7-7.2 m at Anchorage).

### 04b (`04_rivers/04b_month/`): the month, Nov 1 -> Nov 30 23:00, 12 ranks

= 04a (same build) with end 11-30 23:00 (one HRRR record before the bulk file's last) and DT_RST 24 h.
Step 60 KE 1.770937893E-03 = 04a's. Started ~06:30 UTC 2026-12-10; ~16 h expected (~22:30 UTC).

04b blew up at 2022-11-06 ~05:10 (step ~7515, 164 min): `STEP2D: BLOW UP`, VMAX 144 m/s at (i, j) = (220, 370),
node 11, local (46, 12): **the same cell as March's 04b blow-up** (60.648N 148.431W, h 9.7 m, western Prince
William Sound). So March's was not a one-off. Hourly output up to 05:00: |ubar|, |vbar| <= 0.23 m/s within
3 cells, zeta at the cell -0.57 m and rising (March: -0.71 and falling; both near -0.6 to -0.7 m).
Restart kept as `04b_month/croco_rst_2022-11-06.nc` (Nov 6 00:00).

What the pocket has (river grid, h x mask, rows j 370 -> 368, cols i 220 -> 222):
  370:  9.7 13.3 13.7 / 369: 3.1 5.6 5.6 / 368: 3.1 0 5.6
(368, 220) is land in the 00 grid, opened by croco-rivers (h 3.1) as the head cell of source
R60.625N148.425W (Nov rank 360, 1.9 m3/s, v face (220, 368), northward). In March the opened cells were
(368, 220) and (368, 221), with sources R60.625N148.425W (rank 290) and R60.575N148.425W (rank 301) nearby.
April's grid did not open (368, 220), and these two rivers were below April's 90 % share cut: April ran
through the same place without a blow-up. rx0 at the cell is 0.51 in April's grid too (p99 0.45, ~935
cells above 0.5), so slope alone does not single it out. Common to the two blow-ups: the opened dead-end
3.1 m cell(s) at j 368 with small sources feeding them.

`04_rivers/04c_nov06-30`: 04b settings from that restart, Nov 6 00:00 -> Nov 30 23:00 (as March's 04c).
Started ~09:15 UTC 2026-12-10, ~13 h.

Proposed fix (for the user): in `rivers.toml`, merge R60.625N148.425W and R60.575N148.425W into a neighbour
with an open face (as the existing R60.675N148.475W merge in the same area), so (368, 220) is not opened;
or deepen the pocket (rows 368-369) to ~10 m. Either needs a rebuild of the sources and a rerun.
04c result: `MAIN: DONE` at 2022-11-30 22:59, no blow-up, 788 min (finished ~22:12 UTC 2026-12-10).

## Month checks (04b to Nov 6 00:00 + 04c)

`04_rivers/month_checks.py` (March's, November runs and dates, plus drying of source coastal cells)
-> `04_rivers/month_checks.txt`.
- Salinity: no S < 0 in any hour. Surface minimum 0.4-5.7 by day (lowest 0.40 on Nov 15); all-level daily-average
  minimum to 0.56 (Nov 15-17).
- Surface T: wet-cell mean falls 7.44 (Nov 1) -> 5.71 C (Nov 30).
- Springs (Nov 24-27, Anchorage range 10.2 m): 9 of 388 source coastal cells dry some hour (246 m3/s,
  mostly the Copper delta's 37 m3/s pieces for 1-5 h and Susitna 6/7, 85 m3/s, 29 h); none dry half the time.
- **Below freezing, worse than March.** Each cold spell cools upper Cook Inlet past freezing: Nov 4-8
  (surface to -4.6 C), Nov 15-25 (to -4.1 C, 40-65 cells <= -1.8 C), and from Nov 26 a cold snap with no end
  in the run: surface -8.46 C on Nov 29, daily average to -6.46 C, 389 cells <= -1.8 C on Nov 30 and rising.
  636 cells at or below -1.8 C in some hour; the longest (368 h, half the month) on the Knik Arm flats,
  61.44-61.49N 149.40-149.53W, h 2.2 m. HRRR air over upper Cook Inlet (wet cells north of 60.8N): daily mean
  -7.5 C Nov 7, -8.6 to -11.4 C Nov 28-30 (minimum -13.1 C). Real water would form ice at about 0 to -0.3 C at
  these salinities. Upper Cook Inlet in November is not physical in temperature (and density), from about
  Nov 4 on and strongly in the last week. Same open question as March (`gulf_2km_mar/NOTES.md`).

## v2: pocket merge + freezing-point SEA_ICE_NOFLUX (user, 2026-12-10)

User reviewed the two open issues and approved both fixes ("I like it. Let's start with November").

1. **Pocket (blow-up at (220, 370))**: `rivers.toml` v2 adds an override merging R60.625N148.425W into
   R60.575N148.425W (v1 kept as `rivers_v1.toml`). `croco-rivers rivers.toml sources_2022-11b` (log
   `croco_rivers_v2.log`): 387 sources, 4,408 m3/s. Grid vs v1, 3 cells: (368, 220) closed (the dead-end
   3.1 m cell), (367, 220) opened at 62.2 m and (366, 221) closed (the merged source's channel, in 62 m water).
2. **Sub-freezing water**: `SEA_ICE_NOFLUX` defined, with local copies of `get_vbc.F` (line 299) and
   `bulk_flux.F` (line 686) patched: the stock test `T <= -1.8` becomes
   `T <= -0.054 S .and. stflx < 0` (surface T and S of the top level; stflx is the net heat flux, shortwave
   included). So once surface water reaches its own freezing point, net cooling is switched off (stflx and
   srflx = 0, as stock); net warming still goes in. No ice is modelled: no lid, no brine, no latent heat,
   full wind stress.

### 04d (`04_rivers/04d_month_v2/`): the month v2, Nov 1 -> Nov 30 23:00, 12 ranks

= 04b's croco.in with the v2 sources; new binary from 04a's cppdefs.h + the key and the two patched files
(`jobcomp.log`: CROCO is OK). Started ~01:35 UTC 2026-12-11; ~16 h expected.

### 04d result: blew up Nov 12 07:29 at a second pocket; ice clamp works

- 04d ran past Nov 6 05:10 (the 04b blow-up time) and the merged pocket at (220, 370) stayed quiet.
- It blew up at 2022-11-12 07:29 (after 354 min wall). STEP2D VMAX 220.8 m/s at CROCO (233, 383) = grid [383, 233], node 11 local (59, 25). That is 60.881N 147.983W in northern Prince William Sound, ~15 cells NE of the first pocket.
- The cell is one of two cells (j 382-383, i 233, h 4.3 m) that croco-rivers opened for R60.875N147.975W (2.3 m3/s, source into this cell). It touches the original 4.3 m cell at [383, 234]. Hourly surface output up to 07:00 shows nothing unusual: falling tide (zeta -1.74 m, about 2.5 m of water), u -0.2 m/s, T 5.4, S 28.6. Same pattern as the first pocket: a shallow, river-fed, newly opened cell near low water.
- Such cells are common. Of the 718 cells croco-rivers opened, 253 have h < 6 m, and about 180 of those have at most 2 wet neighbours. Merging rivers one at a time does not scale, so this is not fixed per river.
- The restart is kept as `04d_month_v2/croco_rst_2022-11-12.nc` (Nov 12 00:00).
- Freezing clamp, surface hourly, days 1-12, wet cells only:

  | day | Tmin | min(T - Tf) | cells T < Tf - 0.05 | cells T <= -1.8 | cells T < 0 |
  |---:|---:|---:|---:|---:|---:|
  | 1 | -1.15 | -0.268 | 4 | 0 | 22 |
  | 4 | -1.46 | -0.108 | 1 | 0 | 72 |
  | 6 | -1.79 | -0.732 | 14 | 0 | 277 |
  | 7 | -1.92 | -0.858 | 11 | 2 | 325 |
  | 8 | -1.04 | -0.086 | 4 | 0 | 214 |
  | 12 | -0.68 | -0.001 | 0 | 0 | 75 |

  For comparison, 04b/04c reached Tmin -4.56 on Nov 7, with 88 cells below Tf and 53 at or below -1.8. The leftover undershoot (up to 0.86 C, in 11-14 cells) is presumably cold fresh river water or mixing. Only the surface flux is clamped.

### 04e_nov12-30: continuation from the 04d restart

Same binary and inputs as 04d; starts from `../04d_month_v2/croco_rst_2022-11-12.nc` and runs Nov 12 00:00 -> Nov 30 23:00. It was started 2026-12-11 about 07:26 UTC. The idea is the same as 04c: restarts are not bit-exact, so the blow-up may not recur. If it does, a general fix is needed for shallow opened channel cells (for example a minimum depth for opened cells, or a shorter dt) instead of more merges.

### 04e result and v2 month checks

- 04e finished with `MAIN: DONE` (605.9 min wall) at Nov 30 23:00 and did not blow up. Like March's 04c, the non-bit-exact restart got past the second pocket. The shallow opened-cell weakness is still there (see the 04d result).
- `04_rivers/month_checks_v2.py` → `month_checks_v2.txt` covers 04d to Nov 12 00:00 and 04e after it, on the sources_2022-11b grid. It adds a min(T - Tf) column.

| measure | v1 (04b + 04c) | v2 (04d + 04e) |
|---|---|---|
| Surface T min, whole month | -8.46 (Nov 29) | -1.92 (Nov 7) |
| Surface T min, Nov 29 | -8.46 | -1.57 |
| Max cells <= -1.8 in an hour | 389 (Nov 30) | 2 (Nov 7, 1 h each, Copper delta, h 2.2 m) |
| Cells ever <= -1.8 | 636 | 2 |
| Surface min(T - Tf) | not computed | -0.86 (Nov 7) |
| 3D daily-mean T min | -6.46 | -1.34 |
| SST mean, Nov 1 / Nov 30 | 7.44 / 5.71 | 7.44 / 5.72 |
| Surface S min | 0.40 | 0.41 |
| Cells with S < 0 | 0 | 0 |
| Source coastal cells dry some hour | 9 of 388 | 12 of 387 (none half the time) |

- Late in the month, up to 381 cells sit below Tf, but only by 0.25 C or less. The clamp switches off cooling once T reaches Tf, so a small overshoot of one step, plus mixing with cold fresh water, is expected.
- The month mean and shelf SST are essentially unchanged; only the cold-air supercooling in Cook Inlet and the deltas is removed.

## 04f / 04g: hourly 3D u, v rerun (asked 2026-12-15)

The v2 runs (04d, 04e) wrote 3D u, v only as daily means. The user asked for hourly 3D currents in November, as March and April have.
- `04_rivers/04f_nov01-12_uv/`: 04d's binary and setup with U, V on in history, Nov 1 → Nov 12 00:00. It stops before 04d's 07:29 blow-up.
- `04_rivers/04g_nov12-30_uv/`: 04e's setup with U, V on, from the same 04d restart (`04d_month_v2/croco_rst_2022-11-12.nc`) to Nov 30 23:00.
- Only the output switch differs from v2, so the physics are the same. Queued to start automatically after the September peninsula month (one run at a time, 12 ranks each).
- Result (2026-12-16): 04f `MAIN: DONE` (265 records, Nov 1 → 12 00:00, 6.0 h); 04g `MAIN: DONE` (456 records, Nov 12 → 30 23:00, 12.8 h). `croco_his.nc` 19.8 + 34.0 GB, with hourly u, v on all 40 levels and no NaN.
  - zeta is bit-identical to 04d / 04e at the start, middle and end of each run, so the v2 results stand.
  - Seen in the new hourly u (also present in v2, just not visible in daily means): one upper Turnagain Arm cell, (j 389, i 179) u-point, 60.989N 149.828W, h 6.2 m, holds surface |u| 6-8.5 m/s over Nov 9-12, with 7-16 columns above 3 m/s nearby. This is a shallow tidal-bore arm at the head of Cook Inlet. It is far from the Kodiak and Kachemak study regions, and 04g passes it. Not acted on; flagged for review.

## Cleanup (2026-12-17, user: clean up what the new runs replaced)
Deleted the output .nc of 04b_month and 04c_nov06-30 (v1) and the 04d / 04e history files (replaced by 04f / 04g, bit-identical zeta, plus hourly u, v). Kept 04d's Nov 12 restart (04g's initial file) and the 04d / 04e avg and surf files that month_checks_v2.py reads.
