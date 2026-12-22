# unalaska_2km_dec: notes

Plan in PLAN.md. Status 2026-12-18.

## 00-02 grid, tides, currents
- Grid 362 × 333 at 2 km, 115,663 wet cells; the main water body is picked at 165W 56N. Zoom plots: unalaska_bay, akutan_unimak, umnak_samalga (52.5-53.8N), pribilofs.
- The first stitch had the south edge at 53.0N and cut through Umnak and Samalga Pass (log kept as `data/bathymetry/unalaska/stitch_run1_53N.log`). The box was moved to 52.5N, re-stitched, the grid rebuilt and GLORYS refetched (Nov 30 2017 - Jan 2 2018, 221 MB).
- Tides built (FES crop). `croco-ibc` all ok: 34 records, 43067.5-43100.5.
- GloFAS v4 Nov 2017 - Jan 2018 downloaded. USGS: only Russell C near Cold Bay has December 2017 data (discharge and temperature).

## 03 atmosphere
- ERA5 (user OK 2026-12-17). The fetch is blocked: the CDS returns 403 until the account accepts the CDS terms of use (rev. 13) and the data protection and privacy statement (rev. 24). `data/atmosphere/era5/era5_when_open.sh` retries every 15 min and writes `era5_bulk_2017-11-30T21_2018-01-01T00.nc` here once access opens.
- 03a compiled (same setup as the peninsula, freezing patch in), Dec 1 → Dec 4.
- ERA5 bulk written 2026-12-18 14:35 UTC: 748 hourly records, no NaN. tair -9 to 8 C, rhum 0.44-1.0, wind ±20 m/s, patm 966-1037 hPa, radlw_in 205-348 W/m2.
- 03a run 1 (2026-12-18 14:35 → 16:00 UTC): **blew up** at step 4180 of 4320 (Dec 3 21:39), VMAX 38,000 m/s at i 346 j 333 (58.49N 159.07W). That is a wet cell 3.8 m above MSL (h −3.8) at the open north edge in Nushagak Bay. The boundary forcing keeps flats like this flooded; Yakutat has the same kind of pocket at its east edge (10 m zeta, no blow-up).
- Fix, chosen without the user (**for review**): `sims/fix_edge_flats.py` made land of every wet cell with h < 0 within 4 cells of an open edge: 25 cells, all in Bristol Bay (north edge 158.7-159.1W, east edge 56.7-57.1N near Egegik). None are within the tags' 5-95 % box (169.1-159.7W, 54.2-57.6N), so these flats are simply cut back. The original grid is `00_grid_rest/croco_grd_v1.nc`; the log is `00_grid_rest/fix_edge_flats.log`. The new grid is copied to 02_currents and 03_atmosphere (ini/bry need no rebuild: CROCO masks them with the grid). 115,638 wet cells.
- 03a run 2 started 2026-12-18 ~16:10 UTC.
- The Southeast grid (Sitka/Wales) has no such edge cells.
- 03a run 2: `MAIN: DONE` in 88 min, no NaN on wet cells (`sims/check_03a.py`). Daily SST 5.47 / 5.44 / 5.38 C (min 1.3), max daily-mean |u| 0.88 m/s, 326 wet/dry cells, zeta −3.0 to 5.1 m.

## 04 rivers (`04_rivers/`)
`rivers.toml` choices were made without the user and follow the peninsula decisions (**for review**): GloFAS everywhere; USGS flow for Russell C (the only gauge in the box with December 2017 data); Russell C daily-mean temperature for every river; no overrides.
- `croco-rivers rivers.toml sources_2017-12` (log `croco_rivers.log`): 223 rivers found (881 m3/s), 150 kept, 141 sources (796 m3/s), 43 carved, 4 short channels, 276 cells opened. Russell matched at R55.175N162.675W (7.0 m3/s against GloFAS 4.5). Largest source is 63 m3/s (Egegik side, 56.19N 158.59W, near the east edge). No wet cells above MSL are back in the edge band after carving.
- 04a / 04b from `sims/make_04.py`, compiled (patch in), Msrc 300. `run_04.sh` started 2026-12-18 ~17:45 UTC.
- 04a: `MAIN: DONE` in 86 min. 04b month (2026-12-18 18:58 → 12-19 08:08 UTC, 13.2 h): `MAIN: DONE`, 744 hourly records, his 47 GB.
- Month checks (`04_rivers/month_checks.py` → `month_checks.txt`): no cell ever S < 0 or T <= −1.8. Surface S min 17-26. A cold spell Dec 25-31 brings up to 134 surface cells below 0 C, but never more than 3 below their freezing point, and only by up to 0.23 C (the freezing clamp works). Highest zeta in the month is 3.8 m in Nushagak Bay at the north edge, a normal tide there; no hot spots.
