# River sources

Built by `alligator.rivers` (0.1.0) on 2026-12-04. Design: `alligator/design/rivers.md`.

## Summary

- GloFAS river ends in the grid's box with mean >= 1 m3/s: 733, 12797 m3/s
- kept: 148 rivers (148 by the 90% share, then overrides), GloFAS 11521 m3/s
- sources: 161, 13695 m3/s after gauges and overrides
- short channels: 10

## Overrides applied

- R60.475N144.775W: delta: user: evenly spread delta on the map (2026-12-02); span of the distributary mouths in GNIS
- R61.275N150.575W: delta: user (2026-12-04): spread over a delta; 2 km 04a had S < 0 (to -4.15) with all 2,541 m3/s through one face. Span: GNIS delta islands Barrel 150.634W, Big 150.620W, Delta 150.552W and the mouth point 150.576W; Ivan River (150.734W) stays its own
- R61.475N149.325W: mouths: two rivers with own mouths and gauges (GNIS mouths, USGS flows)
- R60.675N148.475W: merge_into: shares its only land face with R60.775N148.475W (western Prince William Sound); user: merge (2026-12-02)

## Review items

- series held: USGS 15284000 (MATANUSKA R AT PALMER AK) covers 2022-07-25T12:00:00 .. 2022-08-31T12:00:00, held at its end value to cover 2022-07-31T12:00:00 .. 2022-09-01T12:00:00 (1 day(s))
- carved: source R61.475N149.325W (Knik) at (416, 192) dries in the wet_reference run: 7 cell(s) deepened to 2.17 m, to always-wet (414, 187)
- carved: source R60.575N151.225W (Kenai) at (364, 139) dries in the wet_reference run: 3 cell(s) deepened to 5.86 m, to always-wet (364, 136)
- carved: source R61.275N150.575W (R61.275N150.575W 1/7) at (405, 160) dries in the wet_reference run: 5 cell(s) deepened to 9.28 m, to always-wet (400, 160)
- carved: source R61.275N150.575W (R61.275N150.575W 2/7) at (406, 159) dries in the wet_reference run: 6 cell(s) deepened to 9.88 m, to always-wet (400, 159)
- carved: source R61.275N150.575W (R61.275N150.575W 3/7) at (407, 159) dries in the wet_reference run: 7 cell(s) deepened to 9.88 m, to always-wet (400, 159)
- carved: source R61.275N150.575W (R61.275N150.575W 4/7) at (408, 155) dries in the wet_reference run: 7 cell(s) deepened to 6.89 m, to always-wet (401, 155)
- carved: source R61.275N150.575W (R61.275N150.575W 5/7) at (408, 156) dries in the wet_reference run: 7 cell(s) deepened to 5.85 m, to always-wet (401, 156)
- carved: source R61.275N150.575W (R61.275N150.575W 6/7) at (408, 157) dries in the wet_reference run: 8 cell(s) deepened to 12.19 m, to always-wet (400, 157)
- carved: source R61.275N150.575W (R61.275N150.575W 7/7) at (408, 158) dries in the wet_reference run: 8 cell(s) deepened to 10.91 m, to always-wet (400, 158)
- carved: source R61.475N149.325W (Matanuska) at (417, 192) dries in the wet_reference run: 8 cell(s) deepened to 2.17 m, to always-wet (414, 187)
- carved: source R60.475N144.775W (Copper 18/23) at (357, 318) dries in the wet_reference run: 8 cell(s) deepened to 2.11 m, to always-wet (349, 318)
- carved: source R60.475N144.775W (Copper 5/23) at (353, 321) dries in the wet_reference run: 6 cell(s) deepened to 2.51 m, to always-wet (347, 321)
- carved: source R60.475N144.775W (Copper 4/23) at (352, 321) dries in the wet_reference run: 5 cell(s) deepened to 2.51 m, to always-wet (347, 321)
- short channel: source R60.475N144.775W (Copper 4/23) at (352, 321): 1 of 2 cells
- carved: source R60.475N144.775W (Copper 1/23) at (352, 313) dries in the wet_reference run: 3 cell(s) deepened to 4.22 m, to always-wet (349, 313)
- short channel: source R60.475N144.775W (Copper 1/23) at (352, 313): 0 of 2 cells
- carved: source R60.475N144.775W (Copper 2/23) at (352, 314) dries in the wet_reference run: 3 cell(s) deepened to 3.24 m, to always-wet (349, 314)
- short channel: source R60.475N144.775W (Copper 2/23) at (352, 314): 1 of 2 cells
- carved: source R60.475N144.775W (Copper 3/23) at (352, 315) dries in the wet_reference run: 3 cell(s) deepened to 2.27 m, to always-wet (349, 315)
- short channel: source R60.475N144.775W (Copper 3/23) at (352, 315): 1 of 2 cells
- carved: source R60.475N144.775W (Copper 6/23) at (354, 313) dries in the wet_reference run: 5 cell(s) deepened to 2.67 m, to always-wet (350, 312)
- short channel: source R60.475N144.775W (Copper 6/23) at (354, 313): 0 of 2 cells
- carved: source R60.475N144.775W (Copper 7/23) at (354, 316) dries in the wet_reference run: 6 cell(s) deepened to 3.78 m, to always-wet (348, 316)
- short channel: source R60.475N144.775W (Copper 7/23) at (354, 316): 0 of 2 cells
- carved: source R60.475N144.775W (Copper 8/23) at (354, 320) dries in the wet_reference run: 7 cell(s) deepened to 2.57 m, to always-wet (347, 320)
- carved: source R60.475N144.775W (Copper 9/23) at (355, 313) dries in the wet_reference run: 6 cell(s) deepened to 2.67 m, to always-wet (350, 312)
- short channel: source R60.475N144.775W (Copper 9/23) at (355, 313): 1 of 2 cells
- carved: source R60.475N144.775W (Copper 10/23) at (355, 316) dries in the wet_reference run: 7 cell(s) deepened to 3.78 m, to always-wet (348, 316)
- short channel: source R60.475N144.775W (Copper 10/23) at (355, 316): 0 of 2 cells
- carved: source R60.475N144.775W (Copper 11/23) at (355, 319) dries in the wet_reference run: 7 cell(s) deepened to 2.15 m, to always-wet (348, 319)
- carved: source R60.475N144.775W (Copper 12/23) at (356, 313) dries in the wet_reference run: 7 cell(s) deepened to 2.67 m, to always-wet (350, 312)
- carved: source R60.475N144.775W (Copper 13/23) at (356, 317) dries in the wet_reference run: 7 cell(s) deepened to 2.16 m, to always-wet (349, 317)
- short channel: source R60.475N144.775W (Copper 13/23) at (356, 317): 0 of 2 cells
- carved: source R60.475N144.775W (Copper 14/23) at (356, 318) dries in the wet_reference run: 7 cell(s) deepened to 2.11 m, to always-wet (349, 318)
- carved: source R60.475N144.775W (Copper 15/23) at (357, 312) dries in the wet_reference run: 7 cell(s) deepened to 2.67 m, to always-wet (350, 312)
- carved: source R60.475N144.775W (Copper 16/23) at (357, 313) dries in the wet_reference run: 8 cell(s) deepened to 2.67 m, to always-wet (350, 312)
- carved: source R60.475N144.775W (Copper 17/23) at (357, 317) dries in the wet_reference run: 8 cell(s) deepened to 2.16 m, to always-wet (349, 317)
- carved: source R60.475N144.775W (Copper 19/23) at (358, 307) dries in the wet_reference run: 5 cell(s) deepened to 2.35 m, to always-wet (357, 303)
- carved: source R60.475N144.775W (Copper 20/23) at (358, 308) dries in the wet_reference run: 6 cell(s) deepened to 2.35 m, to always-wet (357, 303)
- carved: source R60.475N144.775W (Copper 21/23) at (358, 309) dries in the wet_reference run: 7 cell(s) deepened to 3.14 m, to always-wet (351, 309)
- carved: source R60.475N144.775W (Copper 22/23) at (358, 310) dries in the wet_reference run: 8 cell(s) deepened to 5.14 m, to always-wet (350, 310)
- carved: source R60.475N144.775W (Copper 23/23) at (358, 311) dries in the wet_reference run: 8 cell(s) deepened to 3.94 m, to always-wet (350, 311)
- carved: source R60.925N151.725W (R60.925N151.725W) at (385, 124) dries in the wet_reference run: 3 cell(s) deepened to 4.68 m, to always-wet (384, 126)
- carved: source R60.175N144.275W (R60.175N144.275W) at (344, 340) dries in the wet_reference run: 4 cell(s) deepened to 3.22 m, to always-wet (340, 340)
- carved: source R60.375N151.275W (R60.375N151.275W) at (355, 136) dries in the wet_reference run: 2 cell(s) deepened to 8.17 m, to always-wet (355, 134)
- carved: source R60.425N144.725W (R60.425N144.725W) at (351, 326) dries in the wet_reference run: 5 cell(s) deepened to 3.43 m, to always-wet (346, 326)
- carved: source R61.225N150.925W (R61.225N150.925W) at (402, 148) dries in the wet_reference run: 3 cell(s) deepened to 10.23 m, to always-wet (399, 148)
- carved: source R59.825N150.925W (R59.825N150.925W) at (322, 145) dries in the wet_reference run: 3 cell(s) deepened to 5.63 m, to always-wet (320, 144)
- carved: source R60.425N145.525W (R60.425N145.525W) at (359, 304) dries in the wet_reference run: 3 cell(s) deepened to 2.35 m, to always-wet (357, 303)
- carved: source R60.675N152.075W (R60.675N152.075W) at (372, 114) dries in the wet_reference run: 4 cell(s) deepened to 4.87 m, to always-wet (371, 117)
- carved: source R60.425N145.675W (R60.425N145.675W) at (359, 298) dries in the wet_reference run: 1 cell(s) deepened to 2.26 m, to always-wet (358, 298)
- carved: source R59.025N154.175W (R59.025N154.175W) at (282, 54) dries in the wet_reference run: 2 cell(s) deepened to 2.48 m, to always-wet (283, 55)
- carved: source R60.925N149.425W (R60.925N149.425W) at (385, 191) dries in the wet_reference run: 10 cell(s) deepened to 2.32 m, to always-wet (388, 184)
- carved: source R60.325N152.975W (R60.325N152.975W) at (346, 95) dries in the wet_reference run: 2 cell(s) deepened to 4.91 m, to always-wet (345, 96)
- carved: source R61.325N149.725W (R61.325N149.725W) at (408, 182) dries in the wet_reference run: 2 cell(s) deepened to 4.25 m, to always-wet (409, 181)
- carved: source R58.975N153.625W (R58.975N153.625W) at (278, 70) dries in the wet_reference run: 1 cell(s) deepened to 3.72 m, to always-wet (279, 70)
- carved: source R61.275N150.275W (R61.275N150.275W) at (404, 167) dries in the wet_reference run: 2 cell(s) deepened to 9.66 m, to always-wet (402, 167)
- carved: source R60.225N152.575W (R60.225N152.575W) at (346, 100) dries in the wet_reference run: 1 cell(s) deepened to 3.53 m, to always-wet (345, 100)
- carved: source R60.575N152.175W (R60.575N152.175W) at (366, 111) dries in the wet_reference run: 1 cell(s) deepened to 6.17 m, to always-wet (365, 111)
- carved: source R59.875N153.225W (R59.875N153.225W) at (326, 82) dries in the wet_reference run: 3 cell(s) deepened to 2.20 m, to always-wet (326, 85)
- carved: source R60.925N150.025W (R60.925N150.025W) at (385, 175) dries in the wet_reference run: 3 cell(s) deepened to 8.83 m, to always-wet (388, 175)
- carved: source R61.275N150.625W (R61.275N150.625W) at (405, 154) dries in the wet_reference run: 4 cell(s) deepened to 7.52 m, to always-wet (401, 154)
- carved: source R61.225N149.875W (R61.225N149.875W) at (403, 178) dries in the wet_reference run: 1 cell(s) deepened to 6.51 m, to always-wet (403, 177)
- carved: source R60.925N149.175W (R60.925N149.175W) at (385, 192) dries in the wet_reference run: 11 cell(s) deepened to 2.32 m, to always-wet (388, 184)
- carved: source R59.175N154.225W (R59.175N154.225W) at (287, 53) dries in the wet_reference run: 1 cell(s) deepened to 5.53 m, to always-wet (287, 54)
- carved: source R60.275N144.825W (R60.275N144.825W) at (351, 325) dries in the wet_reference run: 5 cell(s) deepened to 3.96 m, to always-wet (346, 325)
- carved: source R60.075N144.075W (R60.075N144.075W) at (338, 347) dries in the wet_reference run: 3 cell(s) deepened to 2.69 m, to always-wet (338, 344)
- short channel: source R60.075N144.075W (R60.075N144.075W) at (338, 347): 0 of 2 cells
- carved: source R60.925N149.625W (R60.925N149.625W) at (387, 185) dries in the wet_reference run: 2 cell(s) deepened to 2.32 m, to always-wet (388, 184)
- carved: source R60.475N145.675W (R60.475N145.675W) at (361, 300) dries in the wet_reference run: 3 cell(s) deepened to 2.18 m, to always-wet (358, 300)
- carved: source R60.775N151.875W (R60.775N151.875W) at (377, 120) dries in the wet_reference run: 4 cell(s) deepened to 5.12 m, to always-wet (373, 120)
- carved: source R58.275N154.325W (R58.275N154.325W) at (238, 49) dries in the wet_reference run: 1 cell(s) deepened to 3.64 m, to always-wet (238, 50)
- carved: source R59.775N151.825W (R59.775N151.825W) at (323, 121) dries in the wet_reference run: 1 cell(s) deepened to 8.22 m, to always-wet (323, 120)
- carved: source R60.825N151.025W (R60.825N151.025W) at (379, 145) dries in the wet_reference run: 2 cell(s) deepened to 10.00 m, to always-wet (381, 145)
- carved: source R60.975N149.475W (R60.975N149.475W) at (387, 190) dries in the wet_reference run: 7 cell(s) deepened to 2.32 m, to always-wet (388, 184)
- carved: source R61.425N149.475W (R61.425N149.475W) at (414, 189) dries in the wet_reference run: 2 cell(s) deepened to 2.17 m, to always-wet (414, 187)
- carved: source R58.625N153.875W (R58.625N153.875W) at (256, 62) dries in the wet_reference run: 1 cell(s) deepened to 5.55 m, to always-wet (255, 62)
- carved: source R61.125N149.975W (R61.125N149.975W) at (396, 175) dries in the wet_reference run: 5 cell(s) deepened to 9.93 m, to always-wet (391, 175)
- carved: source R57.675N153.425W (R57.675N153.425W) at (205, 73) dries in the wet_reference run: 1 cell(s) deepened to 3.67 m, to always-wet (205, 72)
- carved: source R60.475N145.525W (R60.475N145.525W) at (360, 303) dries in the wet_reference run: 3 cell(s) deepened to 2.35 m, to always-wet (357, 303)
- carved: source R60.175N148.425W (R60.175N148.425W) at (345, 221) dries in the wet_reference run: 1 cell(s) deepened to 7.11 m, to always-wet (346, 221)
- carved: source R59.125N154.275W (R59.125N154.275W) at (286, 53) dries in the wet_reference run: 1 cell(s) deepened to 4.33 m, to always-wet (286, 54)
- carved: source R61.425N149.775W (R61.425N149.775W) at (413, 182) dries in the wet_reference run: 1 cell(s) deepened to 5.30 m, to always-wet (412, 182)
- carved: source R58.625N153.725W (R58.625N153.725W) at (257, 67) dries in the wet_reference run: 1 cell(s) deepened to 6.69 m, to always-wet (256, 67)
- carved: source R61.475N149.475W (R61.475N149.475W) at (415, 190) dries in the wet_reference run: 4 cell(s) deepened to 2.17 m, to always-wet (414, 187)
- carved: source R59.875N152.925W (R59.875N152.925W) at (327, 90) dries in the wet_reference run: 1 cell(s) deepened to 7.65 m, to always-wet (326, 90)
- carved: source R58.025N155.025W (R58.025N155.025W) at (223, 29) dries in the wet_reference run: 1 cell(s) deepened to 5.79 m, to always-wet (223, 30)
- override R60.475N144.775W: delta: user: evenly spread delta on the map (2026-12-02); span of the distributary mouths in GNIS
- override R61.275N150.575W: delta: user (2026-12-04): spread over a delta; 2 km 04a had S < 0 (to -4.15) with all 2,541 m3/s through one face. Span: GNIS delta islands Barrel 150.634W, Big 150.620W, Delta 150.552W and the mouth point 150.576W; Ivan River (150.734W) stays its own
- override R61.475N149.325W: mouths: two rivers with own mouths and gauges (GNIS mouths, USGS flows)
- override R60.675N148.475W: merge_into: shares its only land face with R60.775N148.475W (western Prince William Sound); user: merge (2026-12-02)

## Inputs

| file | bytes | SHA-256 |
|---|---|---|
| `/workspaces/croco_pod/sims/gulf_2km/00_grid_rest/croco_grd.nc` | 18057926 | `60f54a8196c36b5114bc6c0c8fb85ea14bd726046680d4ea298e8e0ceffb697d` |
| `/workspaces/croco_pod/sims/gulf_2km/02_currents/croco_ini_mercator_Y2022M08.nc` | 117864229 | `8926b7e5e83ccd09a305f2429e9bb075dfca77ee75ea414abaebca4aa81327b1` |
| `/workspaces/croco_pod/data/rivers/gulf_of_alaska/raw/glofas/glofas_v4_ALL.nc` | 3924355 | `f8da57f45f1c320bfd6003e8d98b681e7cce3ff4e668b53a39b1d3abb2fc1336` |
| `/workspaces/croco_pod/data/rivers/gulf_of_alaska/raw/glofas_aux/ldd_glofas_v4_0.nc` | 21695538 | `d42e7b02ffcdf190e06de60b64e83b6d4640f3c1a3db570f6299efe463fa06f5` |
| `/workspaces/croco_pod/data/rivers/gulf_of_alaska/raw/glofas_aux/uparea_glofas_v4_0.nc` | 86495717 | `e0a90c2f5bc43092241b122317412e6e64b791cba17f35b9b9e5e4ece89be198` |
| `/workspaces/croco_pod/data/rivers/gulf_of_alaska/glacier_fraction_glofas.nc` | 1511712 | `95ae8fbfd80b576dae05f730daffd1d24b51738ede6b40f20049a3f3071a7443` |
| `/workspaces/croco_pod/data/rivers/gulf_of_alaska/raw/usgs/dv_00060_2022-07-25_2022-09-05.json` | 28856 | `a5baba9536ac206a8baf8b0fcfccbfb3a5642af40385e08de9bf5eb7e270561f` |
| `/workspaces/croco_pod/data/rivers/gulf_of_alaska/raw/usgs/dv_00010_2022-07-25_2022-09-05.json` | 55231 | `913351b88d155c799fd9d89d24789210dc0c29e19053d9c7656355ec3c47559a` |

## Config (`/workspaces/croco_pod/sims/gulf_2km/04_rivers/rivers.toml`)

```toml
# croco-rivers config for gulf_2km: copy of sims/gulf/04_rivers/rivers.toml on the 2 km grid (paths unchanged: same layout).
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
wet_reference = "../03_atmosphere/03a_atmosphere/croco_surf.nc"   # gulf_2km: hourly zeta of the 3-day no-river 2 km run
carve_max_cells = 32           # gulf_2km: same distance as 4 km (16 cells x 4 km = 64 km)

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
mouths = [ { name = "Knik", lat = 61.4708, lon = -149.4064, up_lat = 61.4256, up_lon = -148.6319, gauge = "15281000" },
           { name = "Matanuska", lat = 61.4969, lon = -149.2697, up_lat = 61.7908, up_lon = -147.4853, gauge = "15284000" } ]
why = "two rivers with own mouths and gauges (GNIS mouths, USGS flows)"

[[override]]
river = "R60.675N148.475W"
merge_into = "R60.775N148.475W"
why = "shares its only land face with R60.775N148.475W (western Prince William Sound); user: merge (2026-12-02)"

[[override]]
river = "R61.275N150.575W"    # Susitna
delta = { lon = [-150.70, -150.48], lat = [61.15, 61.35] }
why = "user (2026-12-04): spread over a delta; 2 km 04a had S < 0 (to -4.15) with all 2,541 m3/s through one face. Span: GNIS delta islands Barrel 150.634W, Big 150.620W, Delta 150.552W and the mouth point 150.576W; Ivan River (150.734W) stays its own"
```
