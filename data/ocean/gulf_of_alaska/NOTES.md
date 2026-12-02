# Gulf of Alaska ocean state

Ocean model fields for initial and boundary conditions of gulf models.

- `raw/glorys/glorys12_monthly_2022-08.nc`: GLORYS12V1 monthly mean, August 2022, potential
  temperature and salinity, 156.17–143.83W, 53.83–61.83N, 0.5–5728 m (dataset
  `cmems_mod_glo_phy_my_0.083deg_P1M-m`). Used for the 00b profile
  (`sims/gulf/00_grid_rest/00b_stratified/make_profile.py`).

- `raw/glorys/glorys12_daily_2022-07-31_2022-09-01.nc`: GLORYS12V1 daily means
  (`cmems_mod_glo_phy_my_0.083deg_P1D-m`, version 202311), thetao, so, uo, vo, zos, 33 days,
  149 × 97 points × 50 levels, same box; 192 MB, 5 min 14 s (2026-12-02). For the large-scale
  currents (gulf step 02). Time stamps are 00:00 of each day (hours since 1950); whether they mark
  the start or the middle of the daily mean is not checked yet.

Download: `python fetch_glorys.py 2022-08` (monthly) or
`python fetch_glorys.py --daily 2022-07-31 2022-09-01` (logs in `logs/`); needs `croco-copernicus-login`. Git tracks only the
`.md` and `.py` files. Moved here from `sims/gulf/data/` on 2026-12-02.
