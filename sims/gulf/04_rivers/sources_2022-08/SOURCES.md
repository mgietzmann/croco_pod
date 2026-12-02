# River sources

Built by `alligator.rivers` (0.1.0) on 2026-12-02. Design: `alligator/design/rivers.md`.

## Summary

- GloFAS river ends in the grid's box with mean >= 1 m3/s: 733, 12797 m3/s
- kept: 148 rivers (148 by the 90% share, then overrides), GloFAS 11521 m3/s
- sources: 128, 13695 m3/s after gauges and overrides
- short channels: 11

## Overrides applied

- R60.475N144.775W: delta: user: evenly spread delta on the map (2026-12-02); span of the distributary mouths in GNIS
- R61.475N149.325W: mouths: two rivers with own mouths and gauges (GNIS mouths, USGS flows)
- R60.675N148.475W: merge_into: shares its only land face with R60.775N148.475W (western Prince William Sound); user: merge (2026-12-02)

## Review items

- series held: USGS 15284000 (MATANUSKA R AT PALMER AK) covers 2022-07-25T12:00:00 .. 2022-08-31T12:00:00, held at its end value to cover 2022-07-31T12:00:00 .. 2022-09-01T12:00:00 (1 day(s))
- short channel: source R61.025N146.975W (R61.025N146.975W) at (196, 131): 0 of 2 cells
- end cell far from model water: R60.925N149.175W (R60.925N149.175W) 30.5 km from its coastal cell (190, 107)
- short channel: source R60.075N144.075W (R60.075N144.075W) at (169, 174): 0 of 2 cells
- short channel: source R57.025N154.125W (R57.025N154.125W) at (84, 28): 0 of 2 cells
- short channel: source R61.125N146.425W (R61.125N146.425W) at (199, 139): 0 of 2 cells
- short channel: source R60.475N145.525W (R60.475N145.525W) at (180, 152): 0 of 2 cells
- short channel: source R60.675N148.275W (R60.675N148.275W) at (186, 112): 0 of 2 cells
- short channel: source R60.575N148.525W (R60.575N148.525W) at (184, 109): 1 of 2 cells
- short channel: source R60.975N147.675W (R60.975N147.675W) at (194, 122): 1 of 2 cells
- short channel: source R60.475N148.025W (R60.475N148.025W) at (180, 116): 1 of 2 cells
- short channel: source R60.775N148.075W (R60.775N148.075W) at (190, 116): 0 of 2 cells
- short channel: source R60.975N148.325W (R60.975N148.325W) at (194, 112): 0 of 2 cells
- override R60.475N144.775W: delta: user: evenly spread delta on the map (2026-12-02); span of the distributary mouths in GNIS
- override R61.475N149.325W: mouths: two rivers with own mouths and gauges (GNIS mouths, USGS flows)
- override R60.675N148.475W: merge_into: shares its only land face with R60.775N148.475W (western Prince William Sound); user: merge (2026-12-02)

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

## Config (`/workspaces/croco_pod/sims/gulf/04_rivers/rivers.toml`)

```toml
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
```
