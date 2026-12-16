# peninsula_2km_sep: the Alaska Peninsula around Chignik, September 2020, ~2 km

The plan and the user's decisions are in PLAN.md. Box 166.0-151.8W, 53.0-58.5N (the user's 165.1W west edge was moved to 166.0W so Unimak Pass is clear of the boundary).

## Data (2026-12-13)

- **HRRR-AK 2020 check.** `croco-hrrr-ak` on the gulf_2km_apr grid, 2020-09-01T00 → T06 (`scratch/hrrr_test_2020.nc`): 7 records from the 21z and 00z/03z runs (f01-f03), no NaN. The values are plausible: tair -1.4 to 15.3 C, rhum 0.56-1.0, patm 988-1014 hPa, winds to 13 m/s. The 2020 (HRRR-AK v3) files decode with the tool as it is.
- **GLORYS12 daily**, 2020-08-31 → 10-02, box + 1° margin: `data/ocean/alaska_peninsula/fetch_glorys.py` (copy of the gulf one with the box changed). Log in `data/ocean/alaska_peninsula/logs/`.
- **Bathymetry**: new `data/bathymetry/alaska_peninsula/`, a copy of the gulf scripts with `sources.py` changed:
  - box and ETOPO tiles (N60W180, N60W165);
  - Cook Inlet dropped;
  - Zimmermann Aleutian Islands 100 m grid added (InPort 22164; Wayback capture 2016-12-12 of the dead AFSC link, 449 MB, SHA-1 checked), with priority below WGOA;
  - CGOA and WGOA raw files hard-linked from the gulf folder, not downloaded again.
- **USGS gauges** (`data/rivers/alaska_peninsula/raw/usgs/`). The site list (`sites_in_box.txt`) has 25 discharge gauges in the box that ever had daily values. Only 3 have discharge and water temperature for 2020-08-25 → 10-08 (`dv_000{60,10}_2020-08-25_2020-10-08.json`):
  - 15295700 Terror R at mouth (Kodiak);
  - 15297475 Red Cloud R trib (Kodiak);
  - 15297610 Russell C near Cold Bay.

  The Chignik gauges (15297580 Alec R, 15297585 Chignik R at Black Lake outlet) have no 2020 data.
- **GLORYS done**: `glorys12_daily_2020-08-31_2020-10-02.nc`, 225 MB.
- **Bathymetry stitch** (`data/bathymetry/alaska_peninsula/`, `python stitch.py`, about 6 min): 17520 × 14160 cells, 52 × 46 m. Sources (`figures/source.png`):
  - WGOA covers the peninsula's Pacific side from 163.5W east, including Chignik and the Shumagins;
  - AI covers the west and the Bering side to 57N;
  - CGOA covers east Kodiak;
  - GMRT multibeam covers the slope and trench;
  - ETOPO covers the rest (the Bristol Bay and Bering shelf north of 57N).
- **AI grid problem, fixed.** Its TIN runs across islands, so Akutan, Akun, Tigalda, Ugamak and Unalaska came out as 1-5 m deep water and the grid opened them. The fix is a new `stitch.py` layer option, `drop_over_land_m`: AI cells are dropped where the layers below (ETOPO) are land above 5 m. That dropped 409,273 cells, and the islands are land again. First run log: `logs/stitch_run1.log`.
- **AI vertical datum** is not stated in its metadata; MLLW is assumed, as for the other Zimmermann grids.
- **TIN facets** on the AI deep slope and trench (SW corner and 54N 163.5W, deeper than 2000 m) are visible in the hillshade and left as they are, for the grid averaging and smoothing to soften.

## 00 grid (`00_grid_rest/`)

`grid.ini` is gulf_2km's with:
- the new box;
- the bathymetry from `data/bathymetry/alaska_peninsula/bathy.nc`;
- the main water body at 157W, 55.5N.

`build_grid.py` is the gulf one, and `plot_grid.py` has zooms for Chignik, Unimak Pass and the Shumagins.

Result (`grid_report.txt`):
- 414 × 308 rho points with ghosts, so LLm0 412, MMm0 306;
- 112,726 wet (88 %);
- dx 2.00-2.31 km;
- h from -4.98 to 6945 m;
- rx0 p99 0.40.

Checks on the zooms:
- Chignik Bay, the lagoon entrance and the fjords are resolved;
- Unimak Pass is open, and Akutan, Akun and Tigalda are land;
- Ugamak (about 3 km) is a shallow shoal;
- the Shumagins' narrow islands (Nagai, Big Koniuji) are 1-2 cell slivers. The bathymetry has them as land, and they are just narrow at 2 km.

## 01 tides (`01_tides/`)

- `data/tides/alaska_peninsula/`: `croco-aviso-tides` crop from the cache (no download; see NOTES there).
- `tides.ini` is November's with September 2020 dates. `croco_tide_fes2022.nc` has no NaN on wet cells. Medians are M2 0.69 m and K1 0.43 m.
- The maxima (N2 1.21, K1 1.35) are at one extrapolated cell in Ugashik Bay (57.45N 157.57W, h -3.2 m). That is harmless, because only the open-edge heights are used.

## 02 initial + boundary (`02_currents/`)

`ibc.ini` is November's with September 2020 GLORYS and all four edges open (north = 1). `croco-ibc`: all checks ok (`croco_ibc.out`).
- Initial T is 0.62-15.1 C and S is 22.6-34.7.
- The shallow-flats u, v fix changed initial u by up to 2.33 m/s (max |u| 2.60 → 0.58).
- Boundary: 33 records, Aug 31 12:00 → Oct 2 12:00. North-edge S goes down to 19.6 (Bristol Bay river plumes in GLORYS).

## 03 atmosphere (`03_atmosphere/`)

- `croco-hrrr-ak` on the grid, 2020-08-31T21 → 10-01T00, gives `hrrr_ak_bulk_2020-08-31T21_2020-10-01T00.nc` (log `make_bulk.log`).
- **03a** (`03a_atmosphere/`): November 03a's cppdefs.h with OBC_NORTH defined and SEA_ICE_NOFLUX (patched get_vbc.F, bulk_flux.F, kept for consistency). param.h: 412 × 306, NP 4 × 3. "CROCO is OK", and the patch is in Compile. croco.in has September 2020 dates and files, Sep 1 → Sep 4. It starts automatically once the HRRR file is written.
- **GloFAS** v4 Aug-Oct 2020: `data/rivers/alaska_peninsula/glofas_2020-09.ini`, prefix `glofas_v4_sep2020` (log `logs/download_glofas_2020-09.log`).

### HRRR and 03a results (2026-12-13)

- HRRR bulk: 724 hourly records, 2020-08-31 21:00 → 10-01 00:00, evenly spaced, no NaN in any field. Ranges: tair 1.6-17.8 C, wind ±23 m/s, patm 966-1030 hPa, radsw 0-662 W/m². The west column (166W) looks like the interior (tair mean 8.9 vs 10.1 C), so HRRR-AK covers the whole box. Build time 25 min.
- 03a (Sep 1 → Sep 4 00:00): `MAIN: DONE` in 89 min (12 ranks), 73 hourly history records, no blow-up.
  - Daily-mean SST: 11.86 / 11.90 / 11.85 C (min 6.4-7.9, max 14.4-14.8). No NaN on wet cells. Max surface |u| (day 3 mean) 1.19 m/s.
  - zeta has -999 at 651 cells: these are wet/dry flats (h ≤ 0.3 m, e.g. north side of the peninsula near 163-164W). That is the expected dry-cell fill, not an error.
  - North edge (58.5N, Bristol Bay) zeta -2.9 to +3.7 m, which fits the large Bristol Bay tides. No edge noise seen in the numbers; still to look at in maps.
- GloFAS v4 Aug-Oct 2020 downloaded: `raw/glofas/glofas_v4_sep2020_ALL.nc` (3 months concatenated).
- USGS, Sept 2020, all complete (45 days, discharge and daily max/min/mean temperature):
  - 15295700 Terror R at mouth (Kodiak): 165-2450 cfs, mean T 6.7-8.3 C.
  - 15297475 Red Cloud R trib (Kodiak): 1.5-203 cfs, mean T 5.9-10.5 C.
  - 15297610 Russell C near Cold Bay (peninsula): 173-1250 cfs, mean T 5.5-10.0 C.
  - The Chignik River has no 2020 gauge data, so its flow will come from GloFAS only.

## 04 rivers (`04_rivers/`)

`rivers.toml` (user decisions 2026-12-13/14):
- GloFAS v4 everywhere, with USGS flow replacing it for Terror R (15295700, Kodiak) and Russell C (15297610, Cold Bay).
- Russell C daily-mean temperature for every river (glacial and non-glacial site both Russell C, so the glacier file, which ends at 160W, has no effect).
- Chignik River on GloFAS only. Red Cloud R trib dropped (Sep mean 0.67 m3/s, below the tool's 1 m3/s floor).
- Drainage areas from the USGS site service (asked, user OK): `data/rivers/alaska_peninsula/raw/usgs/site_info_15295700_15297610.rdb`, Terror 46.1 sq mi (119.4 km2) and Russell 31.0 sq mi (80.3 km2).
- First build stopped: `R57.525N157.725W at (250, 241): no free land face`. That is a 2.6 m3/s river in Ugashik Bay whose only land face is shared with the Dog Salmon (R57.475N157.675W, 36 m3/s). User: merge it into the Dog Salmon.
- Terror matched the wrong GloFAS river. At the gauge point the closest-area pixel (117 km2) routes 16 km west to 57.675N 153.425W. User OK to move the search point onto the real mouth.
  - 0.05 N caught a 116 km2 river ending at 57.825N, also wrong.
  - 0.10 E (57.694N 153.064W) matches the GloFAS end at the mouth, 57.725N 153.175W, 133 km2. Checked with a copy of the tool's matching rule.
  - GloFAS has 3.8 m3/s there against the gauge's 13.0 in September (Terror Lake hydro).
- `croco-rivers rivers.toml sources_2020-09` (log `croco_rivers.log`): 251 rivers found (1,240 m3/s), 155 kept (90 %), 151 sources (1,135 m3/s), 40 carved drying coastal cells, 2 short channels. Chignik (R56.275N158.675W, 43 m3/s) enters at the inner end of the bay below the lagoon.
- **04a** (`04a_rivers/`): 03a's setup plus PSOURCE, PSOURCE_NCFILE, Msrc 300; grid, ini and runoff from `sources_2020-09`. "CROCO is OK", and the freezing patch is in Compile. 3-day test, Sep 1 → 4.
- 04a result: `MAIN: DONE` in 79 min, no NaN. SST is the same as 03a (11.86 / 11.90 / 11.85 C daily means). The lowest S is 8.05 (day 3) at (290, 251), 58.20N 157.37W, h 4.1, the Egegik mouth. Up to 36 surface cells are more than 1 PSU fresher than 03a. Max daily-mean |u| 1.19 m/s.
- **04b** (`04b_month/`): 04a's binary and setup, Sep 1 → Sep 30 23:00, DT_RST 24, hourly 3D u, v in history (U V T). Started 2026-12-14 after 04a.
- 04b result: `MAIN: DONE` 2026-12-15 07:40 UTC (801 min), 720 hourly history records; `croco_his.nc` 45 GB (hourly 3D u, v).
- `04_rivers/month_checks.py` → `month_checks.txt` (same checks as the 2022 months):
  - no cell ever S < 0; no cell ever T ≤ -1.8 or below the freezing point (min T−Tf 5.75);
  - surface T 5.1-19.7 C (the highs are on shallow flats), wet-cell mean SST 11.85 → 10.13 C over the month;
  - surface S min 1.9-13.2 per day at river mouths.
