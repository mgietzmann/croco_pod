# Gulf of Alaska rivers

River discharge for gulf model river forcing. How it is used: `sims/gulf/04_rivers/NOTES.md`.

- `raw/glofas/`: GloFAS v4.0 historical daily discharge (`cems-glofas-historical`, consolidated,
  0.05°), 2022-07 → 09, grid + 1°; `glofas_v4_Y2022_M0{7,8,9}.nc` + `glofas_v4_ALL.nc`. Downloaded
  2026-12-02 with pytools `download_glofas_river.py` + `glofas.ini` (5 min 51 s, 4 MB; one request per
  month). Needs an ECMWF Early Warning Data Store token in `.secrets/ewds.env`
  (`CDSAPI_URL=https://ewds.climate.copernicus.eu/api`, `CDSAPI_KEY=<token>`, from the EWDS profile
  page; the dataset licence must be accepted on its page first). Log in `logs/`.
- `raw/glofas_aux/`: `ldd_glofas_v4_0.nc` (drainage direction, PCRaster keypad coding, 5 = river
  end, ocean NaN) and `uparea_glofas_v4_0.nc` (upstream area, m²), global 0.05°, from
  `https://confluence.ecmwf.int/download/attachments/242067380/<file>` (public); `SHA256SUMS`.
- `raw/usgs/`: USGS NWIS daily values 2022-07-25 → 09-05 for Copper, Kenai, Knik, Matanuska,
  Little Susitna and Willow Creek gauges: discharge (`dv_00060_*.json`) and water temperature
  (`dv_00010_*.json`).
- `raw/gnis/DomesticNames_AK_Text.zip`: USGS GNIS Alaska names (stream points = mouths), from
  `https://prd-tnm.s3.amazonaws.com/StagedProducts/GeographicNames/DomesticNames/`.
- `raw/rgi/01_rgi60_Alaska.zip`: RGI 6.0 region 01 glacier outlines (outlines mostly ~2000), from OGGM's
  public mirror `https://cluster.klima.uni-bremen.de/~oggm/rgi/www.glims.org/RGI/rgi60_files/` (the
  official RGI 7.0 at NSIDC needs an Earthdata login); `SHA256SUMS`.
- `glacier_fraction.py` → `glacier_fraction_glofas.nc`: basin glacier fraction on the GloFAS grid
  (RGI rasterised at 0.005°, accumulated along the drainage); check: accumulated area / GloFAS upstream
  area = 0.994–0.995 at the 8 largest river ends. Copper 22.0 %, Knik+Matanuska 21.2 %, Kenai 9.0 %,
  Susitna 8.6 %.
- Git tracks `.md`, `.py`, `.ini`.
