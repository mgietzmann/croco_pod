# Four months, Dec 2026: what ran and what needs review

Yakutat Apr 2021, Unalaska Dec 2017, Sitka Jul 2022 and Wales Jun 2022 all finished their month runs (2 km, 12 ranks, dt 60, hourly 3D u/v). Each folder's NOTES.md has the details. This page lists the choices I made without you. Each one is marked **for review** in the NOTES too.

| run | month | records | wall time | month checks |
|---|---|---|---|---|
| yakutat_2km_apr | Apr 2021 | 720 | 7.4 h | no S < 0; one cell at −1.91 °C for 2 h |
| unalaska_2km_dec | Dec 2017 | 744 | 13.2 h | no S < 0, no T ≤ −1.8 |
| sitka_2km_jul (v2) | Jul 2022 | 744 | 17.1 h | no S < 0, no T ≤ −1.8 |
| wales_2km_jun | Jun 2022 | 720 | 17.2 h | one wet/dry cell at S −0.19 for 1 h; no T ≤ −1.8 |

## Choices to review

1. **ERA5 for Sitka and Wales.** HRRR-AK's grid stops near 52N / 128.5W, so it misses all of Wales and southern Sitka. You OK'd ERA5 for Unalaska. Bulk files were made with `era5_when_open.sh` after you opened CDS access.
2. **Masking edge flats** (`sims/fix_edge_flats.py`). Unalaska's 03a blew up on a Nushagak flat 3.8 m above MSL at the open north edge. I turned 25 cells with h < 0 within 4 cells of an open edge into land. Backup `croco_grd_v1.nc`.
3. **Closing Glacier Bay at the north edge** (`sitka_2km_jul/00_grid_rest/close_glacier_bay.py`, 8 cells). The edge cut Glacier Bay twice, so the boundary pushed the tide into it and the Sitka 03a blew up in the Sitakaday Narrows. Applied to Sitka and Wales.
4. **Deepening the Sitakaday Narrows sill to 15 m** (`deepen_narrows.py`, 11 cells). The v1 Sitka month still blew up there at the Jul 13–15 perigean spring tide (up to 6.5 m/s over 3–10 m depth). After the fix, the peak is 4.5–4.6 m/s and both months are stable. This changes real bathymetry in a well-known tidal channel, so it is the biggest physics call on this list.
5. **River deltas** for the Stikine, Skeena, Nass and Taku (the Susitna precedent). Sitka v1 had S < 0 in 24 cells at their mouths; v2 has none. Boxes are in the `rivers.toml` overrides.
6. **Gauge choices** (Sitka and Wales):
   - Antler River removed: a lake-outlet gauge matched to all of Berners Bay at 169 m³/s.
   - Salmon nr Hyder left out of July because its record ends Jul 29; kept for June.
   - Keep overrides for Salmon (Gustavus), Fish Creek and Staney, so their USGS flows are used, not dropped below the share cut.
   - Water temperature comes from Indian R at Sitka for both glacial and non-glacial rivers. The glacier-fraction file has no BC glaciers.
7. **Unalaska:** Russell Creek is the only gauge and its temperature is used for all rivers (7.0 against GloFAS 4.5 m³/s).

## Watch items (not changed)

- **Yakutat, Gustavus pocket** (east edge, i 333–334, j 109–110): zeta reaches 10.1 m. Recommend masking those 4 cells in analysis. Next-highest zeta is 4.1 m.
- **Portland Canal head** (Sitka and Wales): zeta to 5.6–5.7 m, with a spring range of about 10.8 m. It's tide, not river setup, and it looks amplified. Worth checking against a Stewart/Hyder tide gauge before using the canal head.
- **Intertidal hot cell** 57.443N 135.563W (h −0.4): 26 °C (Jul) and 28 °C (Jun). It's one cell, a flat that dries in the sun.

## Kept for reference

Sitka v1 (`04a_rivers_v1`, `04b_month_v1`, `04c_jul15-31_v1`, `month_checks_v1.txt`). Use v2.
