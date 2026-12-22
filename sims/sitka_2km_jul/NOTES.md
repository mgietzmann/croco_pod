# sitka_2km_jul: notes

Plan in PLAN.md. Status 2026-12-18.

## 00-02 grid, tides, currents
- Grid 304 × 500 at 2 km, 108,663 wet cells; the main water body is picked at 136W 54N. Zoom plots: sitka_sound, clarence_strait, dixon_hecate, frederick_chatham. The Wales sim uses a copy of this grid.
- Bathymetry `data/bathymetry/southeast` (ETOPO N60W150 + N60W135, CGOA, GMRT; 92 datum stations).
- Tides built (`data/tides/southeast`). GLORYS May 31 - Aug 2 2022 in one file. `croco-ibc`: initial state at record 31 (Jul 1, 44741.0), 34 records.
- GloFAS v4 May-Aug 2022 downloaded (`data/rivers/southeast/raw/glofas/glofas_v4_jun-jul2022_ALL.nc`). USGS: 18 discharge and 13 temperature gauges (Stikine, Taku, Unuk, Indian R at Sitka, Salmon R near Hyder and others).

## 03 atmosphere
- ERA5, chosen without the user because HRRR-AK stops near 52N / 128.5W; **for review**. The fetch waits for the CDS terms to be accepted (see unalaska_2km_dec/NOTES.md); `era5_when_open.sh` writes `era5_bulk_2022-06-30T21_2022-08-01T00.nc` here.
- 03a compiled with NP_XI 3, NP_ETA 4.
- ERA5 bulk written 2026-12-18 14:35 UTC: 748 hourly records, no NaN; tair 9-26 C, wind ±15 m/s, radsw up to 872 W/m2.
- 03a run 1 (2026-12-19 08:08 → 09:16 UTC): **blew up** at step 2946 (day 2.05), i 89 j 473, 58.505N 135.943W, in Sitakaday Narrows at the Glacier Bay entrance. Hourly output shows the flow through the narrows growing every tide: 2 m/s on day 1 to 8.5 m/s at the end. Cause: the north edge (59.0N) cuts Glacier Bay twice (West Arm 137.0-136.9W, main arm 136.2-136.1W), so the upper bay was tide-forced through the open edge as well as through the narrows from Icy Strait.
- Fix, chosen without the user (**for review**): `00_grid_rest/close_glacier_bay.py` made land of the 8 edge-row cells at those two places, so Glacier Bay becomes a closed fjord (its real heads are near 59.0-59.1N). Lynn Canal (135.4-135.2W) and the open ocean west of 138.2W stay open. Original `croco_grd_v1.nc` kept; the new grid is copied into 02_currents and 03_atmosphere here and in wales_2km_jun. 108,655 wet cells.
- 03a run 2 started 2026-12-19 ~09:35 UTC.
- 03a run 2: `MAIN: DONE` in 100 min, no NaN on wet cells. Daily SST 12.4 / 12.7 / 13.1 C (min 2.6 near tidewater glaciers, max 23 in shallow cells), max daily-mean |u| 0.97 m/s, zeta −3.9 to 4.8 m. The narrows now level off at 3-4.3 m/s (real Sitakaday Narrows currents reach about 4 m/s).

## 04 rivers (`04_rivers/`)
`rivers.toml` choices were made without the user (**for review**), following the peninsula/Yakutat decisions; see the comments at its top.
- Changes made while running it: Salmon R nr Hyder left out for July (its records end Jul 29); Antler R left out (a lake-outlet gauge, 9 m3/s, that matched the whole Berners Bay river at 169 m3/s; same reason as Dangerous R in Yakutat); keep overrides for Salmon R at Gustavus, Fish C and Staney C, which are below the 90 % share cut, so their USGS flow is used.
- `croco-rivers rivers.toml sources_2022-07`: 986 rivers found (23,414 m3/s), 163 kept, 146 sources (20,788 m3/s), 9 carved, 3 short channels. The largest are the Stikine (4,464 m3/s from the gauge; GloFAS 4,626), the Skeena (4,112, GloFAS), the Nass (1,987), and the Taku (1,258 from the gauge; GloFAS 1,341). Unuk 424 (GloFAS 550), Mendenhall 143 (GloFAS 80).
- Review items: 4 BC rivers (Portland Canal / Observatory Inlet / Skeena side channels) end 26-36 km from their coastal cell, because their inlets are narrower than the 2 km grid; they enter at the nearest model water.
- 04a / 04b from `make_04.py`, compiled (patch in). `run_04.sh` started 2026-12-19 ~11:25 UTC.
- 04a: `MAIN: DONE` in 99 min. 04b month (2026-12-19 12:40 → 21:40 UTC): **blew up** on day 14.9 (Jul 15 21:39) at i 89 j 473, the same Sitakaday Narrows place as 03a run 1. The flow through the narrows followed spring/neap: 3.7 m/s at neap, 6.5 m/s at the Jul 13-15 perigean spring (the Jul 13 2022 supermoon). The fastest cells were the sill's shallow east flank (h 3-10 m, Froude ~0.9).
- Fix, chosen without the user (**for review**): `00_grid_rest/deepen_narrows.py` set a 15 m minimum depth on 11 wet cells of the sill (58.43-58.53N, 136.12-135.91W) in `sources_2022-07/croco_grd_rivers.nc` (log `04_rivers/deepen_narrows.log`; the original is `croco_grd_rivers_pre_narrows.nc`). The real sill is about 25 m or deeper, and real currents there peak near 3.5-4 m/s. Local rx0 goes up to ~0.5 next to the deepened cells.
- As in the gulf November month (04d → 04e/04g), the month continues from the 04b restart: `04c_jul15-31` runs from `04b_month/croco_rst_2022-07-15.nc` (Jul 15 00:00) to Jul 31 23:00 on the deepened grid. 04b's history to Jul 15 21:00 (357 hourly records) is kept; days 1-14 used the undeepened sill. Started 2026-12-19 ~22:15 UTC with `sims/run_dir.sh`.
- 04c result: `MAIN: DONE` (2026-12-19 21:42 → 12-20 07:03 UTC), 408 hourly records. The sill held through the rest of the spring tide.
- Month checks v1 (`04_rivers/month_checks_v1.py` → `month_checks_v1.txt`, 04b to Jul 15 00:00 + 04c):
  - **S < 0 in 24 surface cells** (to −1.47 PSU; one cell 209 h): off the Stikine flats (18 cells), the Skeena mouth (6 incl. nearby), the Nass (2, 76 h) and the Taku (1). All four push 1,250-4,500 m3/s through a single source.
  - Tmax 55 C for one hour (Jul 14 21:00) at j 472 i 90, the narrows flank cell next to the blow-up, during a wet/dry change; a precursor of the 04b blow-up.
  - Tmin drops from 3.0 to 0.5 C at the restart in one cell at the open east edge (52.475N 128.483W, a BC inlet where the edge crosses it); boundary-only.
  - No T <= −1.8.
- v1 folders renamed 04a_rivers_v1, 04b_month_v1, 04c_jul15-31_v1 (kept; the result is usable apart from the S < 0 cells).

## 04 rivers v2 (2026-12-20)
Chosen without the user (**for review**), following the Susitna precedent (S < 0 at a big river mouth → spread it over a delta):
- `rivers.toml` (v1 kept as `rivers_v1.toml`) adds delta overrides: Stikine (−132.55..−132.25, 56.52..56.75 → 13 sources of 343 m3/s), Skeena (−130.32..−130.05, 54.00..54.27 → 24 sources), Nass (−130.05..−129.85, 54.92..55.03 → 9), Taku (−134.12..−133.90, 58.28..58.45 → 7).
- The base grid `00_grid_rest/croco_grd.nc` now also has the deepened sill (log `00_grid_rest/deepen_narrows.log`); it equals the Wales grid. `croco-rivers rivers.toml sources_2022-07_v2` (`croco_rivers_v2.log`): 192 sources (20,788 m3/s), 24 carved, 19 short channels.
- New 04a_rivers / 04b_month from `make_04.py`, compiled. The whole month is rerun in one piece on the deepened sill, so days 1-14 no longer use the old sill. Queued behind the Wales 03a (2026-12-20).
- v2 month DONE 2026-12-21 (04a 10:22 UTC Dec 20, 04b 10:22 → 03:30 UTC Dec 21, 17.1 h): 744 hourly records, one piece, no blow-up. This is the month to use; v1 folders are kept for reference.
- v2 month checks (`04_rivers/month_checks.py` → `month_checks.txt`): no cell ever S < 0 (v1: 24 cells), no T ≤ −1.8. Surface Smin about 0.0–1.3 near the big mouths, but not below zero. Tmin 2.6 → 3.5 °C. Tmax 26.0 °C at one intertidal cell (57.443N 135.563W, h −0.4); otherwise ≤ 21.4 °C (144 cells > 20 °C, in Chatham/Frederick Sound shallows). The v1 55 °C spike is gone.
- Narrows (deepened sill): surface speed peaks at 4.5 m/s (v component) during the Jul 13–15 spring tide, and the run stays stable.
- Watch item for review: zeta max 5.7 m at the head of Portland Canal (55.93N 130.00W, h 16.5). This is tidal, not river setup (daily mean +0.3 m): the spring range reaches about 10.8 m on Jul 14–15 and the neap range is about 6.3 m. That looks amplified compared with what I'd expect at Stewart/Hyder. Worth checking against a tide gauge there before anyone uses the canal head. Not changed.
