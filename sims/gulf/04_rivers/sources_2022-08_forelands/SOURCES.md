# River sources

Built by `alligator.rivers` (0.1.0) on 2026-12-03. Design: `alligator/design/rivers.md`.

## Summary

- GloFAS river ends in the grid's box with mean >= 1 m3/s: 733, 12797 m3/s
- kept: 148 rivers (148 by the 90% share, then overrides), GloFAS 11521 m3/s
- sources: 116, 13695 m3/s after gauges and overrides
- short channels: 13

## Overrides applied

- R60.475N144.775W: delta: user: evenly spread delta on the map (2026-12-02); span of the distributary mouths in GNIS
- R61.275N150.575W: coast: 04c test (user, 2026-12-04): upper-inlet river moved to just south of the Forelands, West Foreland side, to see if bypassing the Forelands bottleneck fixes the mid/lower inlet salinity
- R61.475N149.325W: mouths: two rivers with own mouths and gauges (GNIS mouths, USGS flows)
- R60.925N151.725W: coast: 04c test (user, 2026-12-04): upper-inlet river moved to just south of the Forelands, West Foreland side, to see if bypassing the Forelands bottleneck fixes the mid/lower inlet salinity
- R61.225N150.925W: coast: 04c test (user, 2026-12-04): upper-inlet river moved to just south of the Forelands, West Foreland side, to see if bypassing the Forelands bottleneck fixes the mid/lower inlet salinity
- R60.925N149.425W: coast: 04c test (user, 2026-12-04): upper-inlet river moved to just south of the Forelands, East Foreland side, to see if bypassing the Forelands bottleneck fixes the mid/lower inlet salinity
- R61.325N149.725W: coast: 04c test (user, 2026-12-04): upper-inlet river moved to just south of the Forelands, East Foreland side, to see if bypassing the Forelands bottleneck fixes the mid/lower inlet salinity
- R61.275N150.275W: coast: 04c test (user, 2026-12-04): upper-inlet river moved to just south of the Forelands, West Foreland side, to see if bypassing the Forelands bottleneck fixes the mid/lower inlet salinity
- R61.475N149.375W: coast: 04c test (user, 2026-12-04): upper-inlet river moved to just south of the Forelands, East Foreland side, to see if bypassing the Forelands bottleneck fixes the mid/lower inlet salinity
- R61.275N150.625W: coast: 04c test (user, 2026-12-04): upper-inlet river moved to just south of the Forelands, West Foreland side, to see if bypassing the Forelands bottleneck fixes the mid/lower inlet salinity
- R60.925N150.025W: coast: 04c test (user, 2026-12-04): upper-inlet river moved to just south of the Forelands, East Foreland side, to see if bypassing the Forelands bottleneck fixes the mid/lower inlet salinity
- R61.225N149.875W: coast: 04c test (user, 2026-12-04): upper-inlet river moved to just south of the Forelands, East Foreland side, to see if bypassing the Forelands bottleneck fixes the mid/lower inlet salinity
- R60.925N149.625W: coast: 04c test (user, 2026-12-04): upper-inlet river moved to just south of the Forelands, East Foreland side, to see if bypassing the Forelands bottleneck fixes the mid/lower inlet salinity
- R60.825N151.025W: coast: 04c test (user, 2026-12-04): upper-inlet river moved to just south of the Forelands, East Foreland side, to see if bypassing the Forelands bottleneck fixes the mid/lower inlet salinity
- R60.975N149.475W: coast: 04c test (user, 2026-12-04): upper-inlet river moved to just south of the Forelands, East Foreland side, to see if bypassing the Forelands bottleneck fixes the mid/lower inlet salinity
- R61.425N149.475W: coast: 04c test (user, 2026-12-04): upper-inlet river moved to just south of the Forelands, East Foreland side, to see if bypassing the Forelands bottleneck fixes the mid/lower inlet salinity
- R61.125N149.975W: coast: 04c test (user, 2026-12-04): upper-inlet river moved to just south of the Forelands, East Foreland side, to see if bypassing the Forelands bottleneck fixes the mid/lower inlet salinity
- R61.075N151.125W: coast: 04c test (user, 2026-12-04): upper-inlet river moved to just south of the Forelands, West Foreland side, to see if bypassing the Forelands bottleneck fixes the mid/lower inlet salinity
- R60.675N148.475W: merge_into: shares its only land face with R60.775N148.475W (western Prince William Sound); user: merge (2026-12-02)
- R61.425N149.775W: coast: 04c test (user, 2026-12-04): upper-inlet river moved to just south of the Forelands, East Foreland side, to see if bypassing the Forelands bottleneck fixes the mid/lower inlet salinity
- R61.475N149.475W: coast: 04c test (user, 2026-12-04): upper-inlet river moved to just south of the Forelands, East Foreland side, to see if bypassing the Forelands bottleneck fixes the mid/lower inlet salinity
- R60.925N149.975W: coast: 04c test (user, 2026-12-04): upper-inlet river moved to just south of the Forelands, East Foreland side, to see if bypassing the Forelands bottleneck fixes the mid/lower inlet salinity

## Review items

- series held: USGS 15284000 (MATANUSKA R AT PALMER AK) covers 2022-07-25T12:00:00 .. 2022-08-31T12:00:00, held at its end value to cover 2022-07-31T12:00:00 .. 2022-09-01T12:00:00 (1 day(s))
- end cell far from model water: R61.275N150.575W (R61.275N150.575W) 89.1 km from its coastal cell (187, 62)
- short channel: source R61.275N150.575W (R61.275N150.575W) at (187, 62): 0 of 2 cells
- end cell far from model water: R61.325N149.725W (R61.325N149.725W) 115.6 km from its coastal cell (186, 67)
- end cell far from model water: R61.475N149.375W (R61.475N149.375W) 140.2 km from its coastal cell (186, 67)
- end cell far from model water: R61.225N149.875W (R61.225N149.875W) 102.6 km from its coastal cell (186, 67)
- end cell far from model water: R61.425N149.475W (R61.425N149.475W) 132.7 km from its coastal cell (186, 67)
- end cell far from model water: R61.425N149.775W (R61.425N149.775W) 120.7 km from its coastal cell (186, 67)
- end cell far from model water: R61.475N149.475W (R61.475N149.475W) 136.1 km from its coastal cell (186, 67)
- carved: source R60.475N144.775W (Copper 5/8) at (177, 160) dries in the wet_reference run: 3 cell(s) deepened to 6.25 m, to always-wet (174, 160)
- carved: source R60.475N144.775W (Copper 1/8) at (176, 161) dries in the wet_reference run: 2 cell(s) deepened to 5.67 m, to always-wet (174, 161)
- carved: source R60.475N144.775W (Copper 2/8) at (177, 157) dries in the wet_reference run: 2 cell(s) deepened to 3.22 m, to always-wet (175, 157)
- carved: source R60.475N144.775W (Copper 3/8) at (177, 158) dries in the wet_reference run: 3 cell(s) deepened to 8.03 m, to always-wet (174, 158)
- carved: source R60.475N144.775W (Copper 4/8) at (177, 159) dries in the wet_reference run: 3 cell(s) deepened to 6.90 m, to always-wet (174, 159)
- carved: source R60.475N144.775W (Copper 6/8) at (178, 155) dries in the wet_reference run: 2 cell(s) deepened to 2.21 m, to always-wet (176, 155)
- carved: source R60.475N144.775W (Copper 7/8) at (178, 156) dries in the wet_reference run: 3 cell(s) deepened to 5.44 m, to always-wet (175, 156)
- carved: source R60.475N144.775W (Copper 8/8) at (179, 154) dries in the wet_reference run: 3 cell(s) deepened to 4.65 m, to always-wet (176, 154)
- carved: source R60.575N151.225W (Kenai) at (182, 69) dries in the wet_reference run: 1 cell(s) deepened to 7.67 m, to always-wet (182, 68)
- end cell far from model water: R61.225N150.925W (R61.225N150.925W) 74.9 km from its coastal cell (187, 61)
- end cell far from model water: R61.275N150.275W (R61.275N150.275W) 104.0 km from its coastal cell (187, 61)
- end cell far from model water: R61.275N150.625W (R61.275N150.625W) 89.8 km from its coastal cell (187, 61)
- end cell far from model water: R61.075N151.125W (R61.075N151.125W) 55.4 km from its coastal cell (187, 61)
- short channel: source R60.925N151.725W (R60.925N151.725W) at (187, 61): 1 of 2 cells
- short channel: source R61.025N146.975W (R61.025N146.975W) at (196, 131): 0 of 2 cells
- carved: source R60.175N144.275W (R60.175N144.275W) at (171, 171) dries in the wet_reference run: 2 cell(s) deepened to 6.97 m, to always-wet (171, 169)
- end cell far from model water: R60.925N149.425W (R60.925N149.425W) 108.5 km from its coastal cell (185, 68)
- end cell far from model water: R60.925N150.025W (R60.925N150.025W) 78.1 km from its coastal cell (185, 68)
- end cell far from model water: R60.925N149.625W (R60.925N149.625W) 98.2 km from its coastal cell (185, 68)
- end cell far from model water: R60.825N151.025W (R60.825N151.025W) 27.0 km from its coastal cell (185, 68)
- end cell far from model water: R60.975N149.475W (R60.975N149.475W) 107.6 km from its coastal cell (185, 68)
- end cell far from model water: R61.125N149.975W (R61.125N149.975W) 91.3 km from its coastal cell (185, 68)
- end cell far from model water: R60.925N149.975W (R60.925N149.975W) 80.6 km from its coastal cell (185, 68)
- carved: source R60.925N149.425W (R60.925N149.425W) at (185, 68) dries in the wet_reference run: 1 cell(s) deepened to 10.93 m, to always-wet (185, 67)
- carved: source R60.375N151.275W (R60.375N151.275W) at (178, 68) dries in the wet_reference run: 1 cell(s) deepened to 10.12 m, to always-wet (178, 67)
- end cell far from model water: R60.925N149.175W (R60.925N149.175W) 30.5 km from its coastal cell (190, 107)
- carved: source R60.425N144.725W (R60.425N144.725W) at (176, 162) dries in the wet_reference run: 2 cell(s) deepened to 5.60 m, to always-wet (174, 162)
- carved: source R60.675N145.625W (R60.675N145.625W) at (185, 149) dries in the wet_reference run: 1 cell(s) deepened to 7.61 m, to always-wet (185, 148)
- carved: source R60.425N145.675W (R60.425N145.675W) at (180, 150) dries in the wet_reference run: 2 cell(s) deepened to 5.93 m, to always-wet (178, 150)
- carved: source R60.425N145.525W (R60.425N145.525W) at (179, 153) dries in the wet_reference run: 3 cell(s) deepened to 7.64 m, to always-wet (176, 153)
- carved: source R60.675N152.075W (R60.675N152.075W) at (186, 58) dries in the wet_reference run: 1 cell(s) deepened to 6.68 m, to always-wet (185, 58)
- carved: source R59.025N154.175W (R59.025N154.175W) at (142, 28) dries in the wet_reference run: 1 cell(s) deepened to 3.90 m, to always-wet (143, 28)
- carved: source R60.325N152.975W (R60.325N152.975W) at (173, 49) dries in the wet_reference run: 2 cell(s) deepened to 9.28 m, to always-wet (173, 51)
- carved: source R60.225N152.575W (R60.225N152.575W) at (173, 50) dries in the wet_reference run: 1 cell(s) deepened to 9.28 m, to always-wet (173, 51)
- carved: source R59.175N154.225W (R59.175N154.225W) at (144, 27) dries in the wet_reference run: 1 cell(s) deepened to 4.13 m, to always-wet (144, 28)
- carved: source R60.275N144.825W (R60.275N144.825W) at (175, 163) dries in the wet_reference run: 1 cell(s) deepened to 5.90 m, to always-wet (174, 163)
- carved: source R60.075N144.075W (R60.075N144.075W) at (169, 174) dries in the wet_reference run: 1 cell(s) deepened to 4.49 m, to always-wet (168, 174)
- short channel: source R60.075N144.075W (R60.075N144.075W) at (169, 174): 0 of 2 cells
- short channel: source R57.025N154.125W (R57.025N154.125W) at (84, 28): 0 of 2 cells
- carved: source R61.075N148.425W (R61.075N148.425W) at (197, 111) dries in the wet_reference run: 1 cell(s) deepened to 7.80 m, to always-wet (196, 111)
- carved: source R60.775N151.875W (R60.775N151.875W) at (188, 60) dries in the wet_reference run: 2 cell(s) deepened to 7.56 m, to always-wet (186, 60)
- short channel: source R61.125N146.425W (R61.125N146.425W) at (199, 139): 0 of 2 cells
- carved: source R60.475N145.525W (R60.475N145.525W) at (180, 152) dries in the wet_reference run: 3 cell(s) deepened to 4.06 m, to always-wet (177, 152)
- short channel: source R60.475N145.525W (R60.475N145.525W) at (180, 152): 0 of 2 cells
- carved: source R59.125N154.275W (R59.125N154.275W) at (143, 27) dries in the wet_reference run: 1 cell(s) deepened to 3.90 m, to always-wet (143, 28)
- short channel: source R60.675N148.275W (R60.675N148.275W) at (186, 112): 0 of 2 cells
- short channel: source R60.575N148.525W (R60.575N148.525W) at (184, 109): 1 of 2 cells
- short channel: source R60.975N147.675W (R60.975N147.675W) at (194, 122): 1 of 2 cells
- short channel: source R60.475N148.025W (R60.475N148.025W) at (180, 116): 1 of 2 cells
- short channel: source R60.775N148.075W (R60.775N148.075W) at (190, 116): 0 of 2 cells
- short channel: source R60.975N148.325W (R60.975N148.325W) at (194, 112): 0 of 2 cells
- override R60.475N144.775W: delta: user: evenly spread delta on the map (2026-12-02); span of the distributary mouths in GNIS
- override R61.275N150.575W: coast: 04c test (user, 2026-12-04): upper-inlet river moved to just south of the Forelands, West Foreland side, to see if bypassing the Forelands bottleneck fixes the mid/lower inlet salinity
- override R61.475N149.325W: mouths: two rivers with own mouths and gauges (GNIS mouths, USGS flows)
- override R60.925N151.725W: coast: 04c test (user, 2026-12-04): upper-inlet river moved to just south of the Forelands, West Foreland side, to see if bypassing the Forelands bottleneck fixes the mid/lower inlet salinity
- override R61.225N150.925W: coast: 04c test (user, 2026-12-04): upper-inlet river moved to just south of the Forelands, West Foreland side, to see if bypassing the Forelands bottleneck fixes the mid/lower inlet salinity
- override R60.925N149.425W: coast: 04c test (user, 2026-12-04): upper-inlet river moved to just south of the Forelands, East Foreland side, to see if bypassing the Forelands bottleneck fixes the mid/lower inlet salinity
- override R61.325N149.725W: coast: 04c test (user, 2026-12-04): upper-inlet river moved to just south of the Forelands, East Foreland side, to see if bypassing the Forelands bottleneck fixes the mid/lower inlet salinity
- override R61.275N150.275W: coast: 04c test (user, 2026-12-04): upper-inlet river moved to just south of the Forelands, West Foreland side, to see if bypassing the Forelands bottleneck fixes the mid/lower inlet salinity
- override R61.475N149.375W: coast: 04c test (user, 2026-12-04): upper-inlet river moved to just south of the Forelands, East Foreland side, to see if bypassing the Forelands bottleneck fixes the mid/lower inlet salinity
- override R61.275N150.625W: coast: 04c test (user, 2026-12-04): upper-inlet river moved to just south of the Forelands, West Foreland side, to see if bypassing the Forelands bottleneck fixes the mid/lower inlet salinity
- override R60.925N150.025W: coast: 04c test (user, 2026-12-04): upper-inlet river moved to just south of the Forelands, East Foreland side, to see if bypassing the Forelands bottleneck fixes the mid/lower inlet salinity
- override R61.225N149.875W: coast: 04c test (user, 2026-12-04): upper-inlet river moved to just south of the Forelands, East Foreland side, to see if bypassing the Forelands bottleneck fixes the mid/lower inlet salinity
- override R60.925N149.625W: coast: 04c test (user, 2026-12-04): upper-inlet river moved to just south of the Forelands, East Foreland side, to see if bypassing the Forelands bottleneck fixes the mid/lower inlet salinity
- override R60.825N151.025W: coast: 04c test (user, 2026-12-04): upper-inlet river moved to just south of the Forelands, East Foreland side, to see if bypassing the Forelands bottleneck fixes the mid/lower inlet salinity
- override R60.975N149.475W: coast: 04c test (user, 2026-12-04): upper-inlet river moved to just south of the Forelands, East Foreland side, to see if bypassing the Forelands bottleneck fixes the mid/lower inlet salinity
- override R61.425N149.475W: coast: 04c test (user, 2026-12-04): upper-inlet river moved to just south of the Forelands, East Foreland side, to see if bypassing the Forelands bottleneck fixes the mid/lower inlet salinity
- override R61.125N149.975W: coast: 04c test (user, 2026-12-04): upper-inlet river moved to just south of the Forelands, East Foreland side, to see if bypassing the Forelands bottleneck fixes the mid/lower inlet salinity
- override R61.075N151.125W: coast: 04c test (user, 2026-12-04): upper-inlet river moved to just south of the Forelands, West Foreland side, to see if bypassing the Forelands bottleneck fixes the mid/lower inlet salinity
- override R60.675N148.475W: merge_into: shares its only land face with R60.775N148.475W (western Prince William Sound); user: merge (2026-12-02)
- override R61.425N149.775W: coast: 04c test (user, 2026-12-04): upper-inlet river moved to just south of the Forelands, East Foreland side, to see if bypassing the Forelands bottleneck fixes the mid/lower inlet salinity
- override R61.475N149.475W: coast: 04c test (user, 2026-12-04): upper-inlet river moved to just south of the Forelands, East Foreland side, to see if bypassing the Forelands bottleneck fixes the mid/lower inlet salinity
- override R60.925N149.975W: coast: 04c test (user, 2026-12-04): upper-inlet river moved to just south of the Forelands, East Foreland side, to see if bypassing the Forelands bottleneck fixes the mid/lower inlet salinity

## Inputs

| file | bytes | SHA-256 |
|---|---|---|
| `/workspaces/croco_pod/sims/gulf/00_grid_rest/croco_grd.nc` | 4572262 | `620c47f126a71db96f73652feb94c49804ff5457e345a007f330107f5acdfe13` |
| `/workspaces/croco_pod/sims/gulf/02_currents/croco_ini_mercator_Y2022M08.nc` | 30996114 | `4c58151ded5b8f991138ec430e099c600bea2f3f0d5951a319021cb710dfa9e0` |
| `/workspaces/croco_pod/data/rivers/gulf_of_alaska/raw/glofas/glofas_v4_ALL.nc` | 3924355 | `f8da57f45f1c320bfd6003e8d98b681e7cce3ff4e668b53a39b1d3abb2fc1336` |
| `/workspaces/croco_pod/data/rivers/gulf_of_alaska/raw/glofas_aux/ldd_glofas_v4_0.nc` | 21695538 | `d42e7b02ffcdf190e06de60b64e83b6d4640f3c1a3db570f6299efe463fa06f5` |
| `/workspaces/croco_pod/data/rivers/gulf_of_alaska/raw/glofas_aux/uparea_glofas_v4_0.nc` | 86495717 | `e0a90c2f5bc43092241b122317412e6e64b791cba17f35b9b9e5e4ece89be198` |
| `/workspaces/croco_pod/data/rivers/gulf_of_alaska/glacier_fraction_glofas.nc` | 1511712 | `95ae8fbfd80b576dae05f730daffd1d24b51738ede6b40f20049a3f3071a7443` |
| `/workspaces/croco_pod/data/rivers/gulf_of_alaska/raw/usgs/dv_00060_2022-07-25_2022-09-05.json` | 28856 | `a5baba9536ac206a8baf8b0fcfccbfb3a5642af40385e08de9bf5eb7e270561f` |
| `/workspaces/croco_pod/data/rivers/gulf_of_alaska/raw/usgs/dv_00010_2022-07-25_2022-09-05.json` | 55231 | `913351b88d155c799fd9d89d24789210dc0c29e19053d9c7656355ec3c47559a` |

## Config (`/workspaces/croco_pod/sims/gulf/04_rivers/rivers_forelands.toml`)

```toml
# croco-rivers config for gulf 04c (TEST: upper-inlet rivers moved to just south of the Forelands),
# copied from rivers.toml; only the overrides marked 04c differ.
# croco-rivers config for the gulf model (alligator/design/rivers.md). Paths are relative to this file.
grid = "../00_grid_rest/croco_grd.nc"
initial = "../02_currents/croco_ini_mercator_Y2022M08.nc"   # patched for new water cells
glofas = "../../../data/rivers/gulf_of_alaska/raw/glofas/glofas_v4_ALL.nc"
ldd = "../../../data/rivers/gulf_of_alaska/raw/glofas_aux/ldd_glofas_v4_0.nc"
uparea = "../../../data/rivers/gulf_of_alaska/raw/glofas_aux/uparea_glofas_v4_0.nc"
glacier = "../../../data/rivers/gulf_of_alaska/glacier_fraction_glofas.nc"
start = "2022-07-31"          # records from the day before the run
end = "2022-09-01"
select_period = ["2022-08-01", "2022-08-31"]   # mean flow used to rank rivers
share = 0.90
origin = "1900-01-01"
channel_cells = 2
channel_min_depth = 2.0       # m
extend_days = 2               # hold a gauge series' last value this many days past its end
wet_reference = "../03_atmosphere/03a_atmosphere/croco_surf.nc"   # hourly zeta, 10 days: carve coasts that dry (Behaviour 6a)
carve_max_cells = 16           # upper Knik Arm: 15 cells of 4 km flats to deep water (user, 2026-12-02: carve the channel; knik_bathy.png)

# USGS gauges replacing GloFAS for the river each matches (NOTES.md decision 1).
# Knik and Matanuska match the same GloFAS end cell (added); the mouths override below splits them.
[[gauge]]
name = "Copper"
usgs = "../../../data/rivers/gulf_of_alaska/raw/usgs/dv_00060_2022-07-25_2022-09-05.json"
site = "15214000"
lat = 60.6717
lon = -144.7447
area_km2 = 62237.5

[[gauge]]
name = "Kenai"
usgs = "../../../data/rivers/gulf_of_alaska/raw/usgs/dv_00060_2022-07-25_2022-09-05.json"
site = "15266300"
lat = 60.4775
lon = -151.0794
area_km2 = 5231.8

[[gauge]]
name = "Knik"
usgs = "../../../data/rivers/gulf_of_alaska/raw/usgs/dv_00060_2022-07-25_2022-09-05.json"
site = "15281000"
lat = 61.5045
lon = -149.0328
area_km2 = 3159.8

[[gauge]]
name = "Matanuska"
usgs = "../../../data/rivers/gulf_of_alaska/raw/usgs/dv_00060_2022-07-25_2022-09-05.json"
site = "15284000"
lat = 61.6086
lon = -149.0731
area_km2 = 5335.4

[temperature]                 # NOTES.md decision 2
series = "../../../data/rivers/gulf_of_alaska/raw/usgs/dv_00010_2022-07-25_2022-09-05.json"
own = { "15266300" = 5231.8, "15284000" = 5335.4, "15290000" = 160.6 }   # site = area km2
glacial_site = "15284000"     # Matanuska
non_glacial_site = "15294005" # Willow Creek
glacial_fraction = 0.05
salinity = 0.0

[review]                      # extra zoom windows for the maps (the whole grid is always drawn)
zoom = [ { name = "Cook Inlet", lon = [-154.5, -149.0], lat = [59.0, 61.7] },
         { name = "Prince William Sound + Copper", lon = [-149.0, -144.0], lat = [59.7, 61.4] },
         { name = "Kodiak + Shelikof", lon = [-156.0, -151.5], lat = [56.5, 59.2] } ]
label_min_flow = 30           # m3/s: label sources at least this big on zooms

[[override]]
river = "R60.475N144.775W"    # Copper
delta = { lon = [-145.45, -144.90], lat = [60.25, 60.50] }
why = "user: evenly spread delta on the map (2026-12-02); span of the distributary mouths in GNIS"

[[override]]
river = "R61.475N149.325W"    # GloFAS joins the Knik and Matanuska
mouths = [ { name = "Knik", lat = 60.6745, lon = -151.4138, up_lat = 61.4256, up_lon = -148.6319, gauge = "15281000" },
           { name = "Matanuska", lat = 60.6745, lon = -151.4138, up_lat = 61.7908, up_lon = -147.4853, gauge = "15284000" } ]   # 04c test: moved to the East Foreland
why = "two rivers with own mouths and gauges (GNIS mouths, USGS flows)"

[[override]]
river = "R60.675N148.475W"
merge_into = "R60.775N148.475W"
why = "shares its only land face with R60.775N148.475W (western Prince William Sound); user: merge (2026-12-02)"

[[override]]
river = "R61.275N150.575W"
coast = { j = 187, i = 62 }
why = "04c test (user, 2026-12-04): upper-inlet river moved to just south of the Forelands, West Foreland side, to see if bypassing the Forelands bottleneck fixes the mid/lower inlet salinity"

[[override]]
river = "R60.925N151.725W"
coast = { j = 187, i = 61 }
why = "04c test (user, 2026-12-04): upper-inlet river moved to just south of the Forelands, West Foreland side, to see if bypassing the Forelands bottleneck fixes the mid/lower inlet salinity"

[[override]]
river = "R61.225N150.925W"
coast = { j = 187, i = 61 }
why = "04c test (user, 2026-12-04): upper-inlet river moved to just south of the Forelands, West Foreland side, to see if bypassing the Forelands bottleneck fixes the mid/lower inlet salinity"

[[override]]
river = "R61.275N150.275W"
coast = { j = 187, i = 61 }
why = "04c test (user, 2026-12-04): upper-inlet river moved to just south of the Forelands, West Foreland side, to see if bypassing the Forelands bottleneck fixes the mid/lower inlet salinity"

[[override]]
river = "R61.275N150.625W"
coast = { j = 187, i = 61 }
why = "04c test (user, 2026-12-04): upper-inlet river moved to just south of the Forelands, West Foreland side, to see if bypassing the Forelands bottleneck fixes the mid/lower inlet salinity"

[[override]]
river = "R61.075N151.125W"
coast = { j = 187, i = 61 }
why = "04c test (user, 2026-12-04): upper-inlet river moved to just south of the Forelands, West Foreland side, to see if bypassing the Forelands bottleneck fixes the mid/lower inlet salinity"

[[override]]
river = "R61.475N149.375W"
coast = { j = 186, i = 67 }
why = "04c test (user, 2026-12-04): upper-inlet river moved to just south of the Forelands, East Foreland side, to see if bypassing the Forelands bottleneck fixes the mid/lower inlet salinity"

[[override]]
river = "R61.475N149.475W"
coast = { j = 186, i = 67 }
why = "04c test (user, 2026-12-04): upper-inlet river moved to just south of the Forelands, East Foreland side, to see if bypassing the Forelands bottleneck fixes the mid/lower inlet salinity"

[[override]]
river = "R61.325N149.725W"
coast = { j = 186, i = 67 }
why = "04c test (user, 2026-12-04): upper-inlet river moved to just south of the Forelands, East Foreland side, to see if bypassing the Forelands bottleneck fixes the mid/lower inlet salinity"

[[override]]
river = "R61.225N149.875W"
coast = { j = 186, i = 67 }
why = "04c test (user, 2026-12-04): upper-inlet river moved to just south of the Forelands, East Foreland side, to see if bypassing the Forelands bottleneck fixes the mid/lower inlet salinity"

[[override]]
river = "R61.425N149.475W"
coast = { j = 186, i = 67 }
why = "04c test (user, 2026-12-04): upper-inlet river moved to just south of the Forelands, East Foreland side, to see if bypassing the Forelands bottleneck fixes the mid/lower inlet salinity"

[[override]]
river = "R61.425N149.775W"
coast = { j = 186, i = 67 }
why = "04c test (user, 2026-12-04): upper-inlet river moved to just south of the Forelands, East Foreland side, to see if bypassing the Forelands bottleneck fixes the mid/lower inlet salinity"

[[override]]
river = "R60.925N149.425W"
coast = { j = 185, i = 68 }
why = "04c test (user, 2026-12-04): upper-inlet river moved to just south of the Forelands, East Foreland side, to see if bypassing the Forelands bottleneck fixes the mid/lower inlet salinity"

[[override]]
river = "R60.925N149.625W"
coast = { j = 185, i = 68 }
why = "04c test (user, 2026-12-04): upper-inlet river moved to just south of the Forelands, East Foreland side, to see if bypassing the Forelands bottleneck fixes the mid/lower inlet salinity"

[[override]]
river = "R60.975N149.475W"
coast = { j = 185, i = 68 }
why = "04c test (user, 2026-12-04): upper-inlet river moved to just south of the Forelands, East Foreland side, to see if bypassing the Forelands bottleneck fixes the mid/lower inlet salinity"

[[override]]
river = "R60.925N150.025W"
coast = { j = 185, i = 68 }
why = "04c test (user, 2026-12-04): upper-inlet river moved to just south of the Forelands, East Foreland side, to see if bypassing the Forelands bottleneck fixes the mid/lower inlet salinity"

[[override]]
river = "R61.125N149.975W"
coast = { j = 185, i = 68 }
why = "04c test (user, 2026-12-04): upper-inlet river moved to just south of the Forelands, East Foreland side, to see if bypassing the Forelands bottleneck fixes the mid/lower inlet salinity"

[[override]]
river = "R60.825N151.025W"
coast = { j = 185, i = 68 }
why = "04c test (user, 2026-12-04): upper-inlet river moved to just south of the Forelands, East Foreland side, to see if bypassing the Forelands bottleneck fixes the mid/lower inlet salinity"

[[override]]
river = "R60.925N149.975W"
coast = { j = 185, i = 68 }
why = "04c test (user, 2026-12-04): upper-inlet river moved to just south of the Forelands, East Foreland side, to see if bypassing the Forelands bottleneck fixes the mid/lower inlet salinity"
```
