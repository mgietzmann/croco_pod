# yakutat_2km_apr: the 2 km Yakutat model in April 2021

See PLAN.md for the why. Steps are recorded as in sims/peninsula_2km_sep.

## Data

- Bathymetry `data/bathymetry/yakutat`: sources.py copied from alaska_peninsula with a new box, tiles and zooms. CGOA and the ETOPO tiles N60W150 and N75W150 are hard links to gulf_of_alaska, so there was no new download except the CO-OPS datums (22 stations). `stitch.py`: CGOA has 88.3 M cells and GMRT 62.5 M. The inside waters (Icy Strait, Lynn Canal) are ETOPO only.
- GLORYS `data/ocean/yakutat`: daily 2021-03-31 → 05-02, 151 MB.
- USGS `data/rivers/yakutat` (`../fetch_usgs.py`, new reusable fetcher): discharge for 7 gauges and temperature for 4 (Situk, Italio, Dangerous R, Salmon R at Gustavus). Drainage areas are in `raw/usgs/site_info.rdb`.
- GloFAS v4 Mar-May 2021: `data/rivers/yakutat/glofas_2021-04.ini`.

## 00 grid

`grid.ini` uses the peninsula settings on the new box, with the main water body at 141.0W 58.5N. The grid is 333 × 222 interior points, 58,158 wet of 75,040 (78 %), dx 1.89-2.12 km, rx0 p99 0.34. Zooms are in `grid_yakutat_bay.png`, `grid_icy_bay.png` and `grid_cross_sound.png`. Yakutat Bay, Russell Fiord, Icy Bay and the Cross Sound passages are open.

## 01 tides, 02 initial + boundary

- Tides: `data/tides/yakutat` (FES crop from the cache) → `croco_tide_fes2022.nc`.
- `croco-ibc` gave all ok: 33 records, Mar 31 12:00 → May 2 12:00.
  - A stray run of the unedited copied ibc.ini rewrote the peninsula's 02_currents ini/bry (2026-12-17 20:03 UTC), from the same inputs and config. Checked: the peninsula ini equals its croco-rivers copy everywhere except the 372 cells the rivers build opened (u, v identical), so the content is unchanged.
  - The same slip happened once more (2026-12-17 ~20:40 UTC), when the Unalaska copy of this ibc.ini ran unedited and rewrote this folder's ini/bry from this folder's own config and inputs. The output was the same 33 records, 44284.5-44316.5, so nothing changed.

## 03 atmosphere

HRRR-AK build `hrrr_ak_bulk_2021-03-31T21_2021-05-01T00.nc` (log `make_bulk.log`). 03a has the peninsula 03a setup, 333 × 222, and compiles ("CROCO is OK", patch in). It starts automatically when HRRR is written.
- HRRR result: 724 hourly records, Mar 31 21:00 → May 1 00:00, no NaN. tair -27 to 16 C (the low end is over the icefields), wind ±26 m/s, patm 980-1035 hPa.
- 03a result: `MAIN: DONE` in 44 min, no NaN on wet cells. Daily SST 4.84 / 4.85 / 4.87 C, max daily-mean |u| 1.34 m/s. 314 wet/dry cells; tidal range median 3.1 m, up to 6.5 m in Icy Strait / Glacier Bay.
  - **Watch item:** zeta reaches 7.99 m at two east-edge columns (i 333-334, 58.46-58.47N 135.5W, h -1.1 / -3.3 m). These are Gustavus tidal flats that sit above MSL and are held wet by the open-boundary forcing. They were stable over the 3 days; not changed.
  - The constant 5.2 m cells near 60.3N 145W are perched ponds on the Copper flats (min = max).

## 04 rivers (`04_rivers/`)

`rivers.toml` choices were made without the user and follow the peninsula decisions. **For review**:
- GloFAS everywhere, with USGS flow for the Alsek at Dry Bay, Situk, Italio and Salmon R at Gustavus. All matched their GloFAS rivers; for example the Alsek at R59.175N138.575W gives 254 m3/s against GloFAS 239.
- Situk daily-mean temperature for every river. It is one of only two gauges with April temperature (both clearwater), so there is no glacial split.
- Not used: Chilkat (mouth east of the box), Klehini (no data), Dangerous R (lake outlet, no area, flat record).
- v1 (`rivers_v1.toml`, `sources_2021-04_v1`) had two Lynn Canal head rivers (R59.225N135.525W, R59.325N135.575W) placed 39-44 km from their ends, near 59.03N 136.10W. Their ends are east of the box, so v2 drops them.
- v2 adds the gulf's Copper delta override (user, 2026-12-02; the Copper mouth is inside this box at the west end).
- v2 result: 316 rivers found (2,477 m3/s), 144 kept, 155 sources (2,157 m3/s), 43 carved.
- 04a / 04b made with `sims/make_04.py` (new: the peninsula's hand steps as a script). Msrc 300. `sims/run_04.sh` runs 04a and, if it reaches MAIN: DONE, the month. Started 2026-12-17 ~22:05 UTC.
- 04a result: `MAIN: DONE`, no NaN. SST is the same as 03a (4.83 / 4.85 / 4.86 C). The lowest S is 11.2 (day 3) at the Alsek mouth, (149, 245), 59.18N 138.56W, h 6.0. Up to 63 surface cells are more than 1 PSU fresher than 03a. The month (04b) was started by run_04.sh right after.
- 04b month result (2026-12-18): `MAIN: DONE` in 7.4 h (Dec 17 22:29 → Dec 18 05:52 UTC), 720 hourly records, his 28 GB. Checks: `04_rivers/month_checks.py` → `month_checks.txt`.
  - No surface cell ever had S < 0. Surface S min goes from 12 to 0.9 over the month as the rivers rise.
  - One cell reached T <= -1.8 for 2 h (−1.91 C on Apr 10, 59.806N 140.179W, h −1.0 m, an intertidal cell); it is the same cold snap (Apr 8-12) when up to 51 cells were below 0 C. Tmax reaches 19.7 C in late April in shallow flats.
  - **Watch item, grown:** the east-edge Gustavus flats pocket (i 333-334, j 109-110, 58.46-58.47N 135.5W) reaches zeta 10.1 m on Apr 30 (daily max 5.2-10.1 m, following spring/neap; it is not growing steadily). It is 4 cells at the open boundary in Icy Strait, ~240 km from Yakutat Bay. The next-highest zeta anywhere is 4.1 m (upper Lynn Canal / Chilkat area). Recommend masking these 4 cells in any analysis; not changed.
