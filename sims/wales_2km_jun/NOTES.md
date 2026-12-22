# wales_2km_jun: notes

Plan in PLAN.md; the same domain and choices as sitka_2km_jul (see its NOTES.md). Status 2026-12-18.

- Grid copied from sitka_2km_jul. Tides with June dates. `croco-ibc` all ok: initial state at record 1 (Jun 1, 44711.0), 33 records.
- ERA5 waits for the CDS terms (see sitka_2km_jul/NOTES.md); `era5_when_open.sh` writes `era5_bulk_2022-05-31T21_2022-07-01T00.nc` here. 03a compiled, starting Jun 1.
- Grid changed 2026-12-19: Glacier Bay closed at the north edge (see sitka_2km_jul/NOTES.md); v1 kept.
- To run last (user, 2026-12-17).
- Grid changed 2026-12-19: the Sitakaday Narrows sill deepened to 15 m (11 cells; `00_grid_rest/deepen_narrows.log`, script and reason in sitka_2km_jul). The Sitka July month blew up there at the Jul 15 perigean spring, and June 2022 has one too (the Jun 14 supermoon). Pre-fix grid: `croco_grd_pre_narrows.nc`.
- ERA5 bulk 2026-12-20: 724 hourly records, no NaN, ranges sane (tair 5.8–26 °C, winds to 17 m/s).
- 03a (3 days, after both grid fixes) DONE 2026-12-20 in 100 min: 73 records, SST 2.0–22.4 °C, no NaN on wet cells, zeta −3.8 to 4.8 m, narrows surface speed up to 2.9 m/s on day 3 (still spinning up; Sitka after the fix: 3–4.3).
- Rivers 2026-12-20 (`04_rivers/croco_rivers.log`): 243 sources, 23,523 m³/s (June snowmelt; Sitka July v2 had 20,788). Same choices as Sitka v2: deltas for the Stikine, Skeena, Nass, Taku; Antler removed; keep overrides for Salmon (Gustavus), Fish C, Staney (added after croco-rivers stopped on Fish C). Salmon nr Hyder 15008000 kept: its record covers June. 28 sources carved, 20 short channels.
- 04a / 04b built with make_04 (month end 2022-06-30 23:00), compiled (freezing patch in). Queued to run after Sitka v2; started 2026-12-21 about 03:40 UTC (the first queue waiter matched its own pgrep pattern and sat idle for a few minutes).
- Month DONE 2026-12-21 (04a 03:40 → 05:10 UTC, 04b 05:10 → 22:22 UTC, 17.2 h): 720 hourly records, one piece, no blow-up.
- Month checks (`04_rivers/month_checks.py` → `month_checks.txt`, day offset 44710): no T ≤ −1.8; Tmin 1.9 → 2.7 °C. One cell has S < 0 for one hour (−0.19 at hour 688, Jun 29 16:00, 54.023N 130.175W, h 2.9, Skeena delta). The cell dries at every spring low tide (zeta pinned at −2.71) and the reading comes as it re-wets, so it is a wet/dry artifact, not river overload. Left as is.
- Tmax 28.4 °C at the same intertidal cell as Sitka (57.443N 135.563W, h −0.4); every other cell ≤ 19.8 °C.
- Narrows surface speed peaks at 4.6 m/s (Jun 14 spring tide), stable.
- Watch item (same as Sitka): zeta max 5.6 m at the head of Portland Canal; tidal range there looks amplified. For review.
