# Sources of hrrr_test_2020.nc

Built by `alligator.hrrr_ak` (0.1.0) on 2026-12-13. Design: `alligator/design/hrrr_ak.md`.

- Grid: `../../gulf_2km_apr/00_grid_rest/croco_grd.nc`
- Period: 2020-09-01T00 to 2020-09-01T06 UTC, 7 hourly records
- Archive: https://noaa-hrrr-bdp-pds.s3.amazonaws.com/ (cache `/workspaces/croco_pod/.cache/hrrr_ak`)
- Fields: TMP (2 m above ground), RH (2 m above ground), DSWRF (surface), USWRF (surface), DLWRF (surface), ULWRF (surface), APCP (surface), UGRD (10 m above ground), VGRD (10 m above ground), MSLMA (mean sea level), LAND (surface)
- Conversions: tair = TMP - 273.15; rhum = RH/100; radsw = DSWRF - USWRF; radlw = ULWRF - DLWRF; radlw_in = DLWRF; prate = APCP(1 h) x 2.4 cm/day; winds rotated to the grid; patm = MSLMA

| valid hour (UTC) | file |
|---|---|
| 2020-09-01 00 | `hrrr.20200831/alaska/hrrr.t21z.wrfsfcf03.ak.grib2` |
| 2020-09-01 01 | `hrrr.20200901/alaska/hrrr.t00z.wrfsfcf01.ak.grib2` |
| 2020-09-01 02 | `hrrr.20200901/alaska/hrrr.t00z.wrfsfcf02.ak.grib2` |
| 2020-09-01 03 | `hrrr.20200901/alaska/hrrr.t00z.wrfsfcf03.ak.grib2` |
| 2020-09-01 04 | `hrrr.20200901/alaska/hrrr.t03z.wrfsfcf01.ak.grib2` |
| 2020-09-01 05 | `hrrr.20200901/alaska/hrrr.t03z.wrfsfcf02.ak.grib2` |
| 2020-09-01 06 | `hrrr.20200901/alaska/hrrr.t03z.wrfsfcf03.ak.grib2` |
