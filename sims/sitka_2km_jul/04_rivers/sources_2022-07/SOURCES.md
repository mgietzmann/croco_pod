# River sources

Built by `alligator.rivers` (0.1.0) on 2026-12-19. Design: `alligator/design/rivers.md`.

## Summary

- GloFAS river ends in the grid's box with mean >= 1 m3/s: 986, 23414 m3/s
- kept: 163 rivers (160 by the 90% share, then overrides), GloFAS 21099 m3/s
- sources: 146, 20788 m3/s after gauges and overrides
- short channels: 3

## Overrides applied

- R58.425N135.775W: keep: gauge Salmon (Gustavus) (15057596) matches it; below the 90 % share cut, kept so the USGS flow is used
- R55.825N133.175W: keep: gauge Staney (15081497) matches it; below the 90 % share cut, kept so the USGS flow is used
- R55.375N131.175W: keep: gauge Fish C (Ketchikan) (15072000) matches it; below the 90 % share cut, kept so the USGS flow is used

## Review items

- carved: source R56.675N132.275W (Stikine) at (366, 191) dries in the wet_reference run: 3 cell(s) deepened to 6.90 m, to always-wet (363, 191)
- carved: source R54.225N129.875W (R54.225N129.875W) at (228, 258) dries in the wet_reference run: 3 cell(s) deepened to 6.72 m, to always-wet (228, 255)
- carved: source R58.525N133.925W (Taku) at (464, 145) dries in the wet_reference run: 2 cell(s) deepened to 3.95 m, to always-wet (462, 145)
- carved: source R58.425N134.075W (R58.425N134.075W) at (464, 144) dries in the wet_reference run: 2 cell(s) deepened to 8.92 m, to always-wet (462, 144)
- end cell far from model water: R54.625N129.875W (R54.625N129.875W) 25.8 km from its coastal cell (266, 256)
- short channel: source R58.975N136.525W (R58.975N136.525W) at (498, 72): 0 of 2 cells
- short channel: source R53.375N128.525W (R53.375N128.525W) at (190, 304): 0 of 2 cells
- end cell far from model water: R55.475N129.475W (R55.475N129.475W) 33.3 km from its coastal cell (304, 261)
- end cell far from model water: R55.475N129.425W (R55.475N129.425W) 36.4 km from its coastal cell (304, 261)
- carved: source R56.375N131.975W (R56.375N131.975W) at (354, 203) dries in the wet_reference run: 1 cell(s) deepened to 5.15 m, to always-wet (353, 203)
- short channel: source R55.425N129.875W (R55.425N129.875W) at (302, 261): 1 of 2 cells
- carved: source R58.325N133.975W (R58.325N133.975W) at (463, 145) dries in the wet_reference run: 1 cell(s) deepened to 3.95 m, to always-wet (462, 145)
- end cell far from model water: R54.525N129.975W (R54.525N129.975W) 28.8 km from its coastal cell (254, 249)
- carved: source R53.575N129.575W (R53.575N129.575W) at (193, 276) dries in the wet_reference run: 3 cell(s) deepened to 4.91 m, to always-wet (191, 277)
- carved: source R58.475N135.825W (R58.475N135.825W) at (473, 91) dries in the wet_reference run: 1 cell(s) deepened to 5.86 m, to always-wet (473, 90)
- carved: source R56.175N131.475W (R56.175N131.475W) at (344, 216) dries in the wet_reference run: 1 cell(s) deepened to 7.36 m, to always-wet (344, 215)
- override R58.425N135.775W: keep: gauge Salmon (Gustavus) (15057596) matches it; below the 90 % share cut, kept so the USGS flow is used
- override R55.825N133.175W: keep: gauge Staney (15081497) matches it; below the 90 % share cut, kept so the USGS flow is used
- override R55.375N131.175W: keep: gauge Fish C (Ketchikan) (15072000) matches it; below the 90 % share cut, kept so the USGS flow is used

## Inputs

| file | bytes | SHA-256 |
|---|---|---|
| `/workspaces/croco_pod/sims/sitka_2km_jul/00_grid_rest/croco_grd.nc` | 18430470 | `3ed72b96f6d53e99d0ff26c4b0aa1516813924f36db7763c251981ae695178f4` |
| `/workspaces/croco_pod/sims/sitka_2km_jul/02_currents/croco_ini_mercator_Y2022M07.nc` | 128025112 | `bb8914db1553c202252884bf3b6caeaa514181dce784f8cb4578cbdefc177132` |
| `/workspaces/croco_pod/data/rivers/southeast/raw/glofas/glofas_v4_jun-jul2022_ALL.nc` | 5810473 | `8388f0f88096d5f2cd2703780cf61e407936ec0d60e5dd8479d5dc2051e4752f` |
| `/workspaces/croco_pod/data/rivers/gulf_of_alaska/raw/glofas_aux/ldd_glofas_v4_0.nc` | 21695538 | `d42e7b02ffcdf190e06de60b64e83b6d4640f3c1a3db570f6299efe463fa06f5` |
| `/workspaces/croco_pod/data/rivers/gulf_of_alaska/raw/glofas_aux/uparea_glofas_v4_0.nc` | 86495717 | `e0a90c2f5bc43092241b122317412e6e64b791cba17f35b9b9e5e4ece89be198` |
| `/workspaces/croco_pod/data/rivers/gulf_of_alaska/glacier_fraction_glofas.nc` | 1511712 | `95ae8fbfd80b576dae05f730daffd1d24b51738ede6b40f20049a3f3071a7443` |
| `/workspaces/croco_pod/data/rivers/southeast/raw/usgs/dv_00060_2022-05-25_2022-08-08.json` | 127622 | `a826a7e1a919377be45458431080f7ae63204204addcbfacae0fe7a929c4ab0c` |
| `/workspaces/croco_pod/data/rivers/southeast/raw/usgs/dv_00010_2022-05-25_2022-08-08.json` | 255759 | `260a88f2a456c9554a07db4a2aa51ffebe91303eb5f7907e48475bc7cb95ad3f` |

## Config (`/workspaces/croco_pod/sims/sitka_2km_jul/04_rivers/rivers.toml`)

```toml
# croco-rivers config for sitka_2km_jul (July 2022), adapted from sims/yakutat_2km_apr/04_rivers/rivers.toml.
# Chosen without the user, following the peninsula/Yakutat decisions (for review): GloFAS everywhere; USGS flow replaces
# it at the Alaska gauges with complete June-July 2022 data (BC rivers such as the Nass and Skeena stay on GloFAS).
# Left out: Tyee Lk outlet (hydro, 0 flow), Sawmill C below tailrace (same river as 15088000), Lemon C (missing days),
# Leask C, Twelvemile C and Greens C (under 26 km2, below what GloFAS resolves).
# Antler R (lake outlet, 9 m3/s) left out: it matched the whole Berners Bay river (GloFAS 169 m3/s).
# Salmon R nr Hyder (15008000) left out for July: its flow and temperature records end Jul 29. Areas from site_info.rdb (sq mi x 2.59).
# Temperature: each gauge with a daily-mean temperature series drives its own river; every other river uses
# Indian R at Sitka (no glacial split: the glacier-fraction file ends at 136W / 52N and has no BC glaciers).
grid = "../00_grid_rest/croco_grd.nc"
initial = "../02_currents/croco_ini_mercator_Y2022M07.nc"
glofas = "../../../data/rivers/southeast/raw/glofas/glofas_v4_jun-jul2022_ALL.nc"
ldd = "../../../data/rivers/gulf_of_alaska/raw/glofas_aux/ldd_glofas_v4_0.nc"        # global
uparea = "../../../data/rivers/gulf_of_alaska/raw/glofas_aux/uparea_glofas_v4_0.nc"  # global
glacier = "../../../data/rivers/gulf_of_alaska/glacier_fraction_glofas.nc"  # unused in effect (one temperature site)
start = "2022-06-30"          # records from the day before the run
end = "2022-08-01"
select_period = ["2022-07-01", "2022-07-31"]   # mean flow used to rank rivers
share = 0.90
origin = "1900-01-01"
channel_cells = 2
channel_min_depth = 2.0       # m
extend_days = 2
wet_reference = "../03_atmosphere/03a_atmosphere/croco_surf.nc"   # hourly zeta of the 3-day no-river run
carve_max_cells = 32

[[gauge]]
name = "Unuk"
usgs = "../../../data/rivers/southeast/raw/usgs/dv_00060_2022-05-25_2022-08-08.json"
site = "15015595"
lat = 56.2406
lon = -130.8803
area_km2 = 1929.5

[[gauge]]
name = "Stikine"
usgs = "../../../data/rivers/southeast/raw/usgs/dv_00060_2022-05-25_2022-08-08.json"
site = "15024800"
lat = 56.7079
lon = -132.1320
area_km2 = 50841.5

[[gauge]]
name = "Taku"
usgs = "../../../data/rivers/southeast/raw/usgs/dv_00060_2022-05-25_2022-08-08.json"
site = "15041200"
lat = 58.5386
lon = -133.7000
area_km2 = 16834.9

[[gauge]]
name = "Mendenhall"
usgs = "../../../data/rivers/southeast/raw/usgs/dv_00060_2022-05-25_2022-08-08.json"
site = "15052500"
lat = 58.4294
lon = -134.5746
area_km2 = 219.6

[[gauge]]
name = "Salmon (Gustavus)"
usgs = "../../../data/rivers/southeast/raw/usgs/dv_00060_2022-05-25_2022-08-08.json"
site = "15057596"
lat = 58.4450
lon = -135.7400
area_km2 = 86.0

[[gauge]]
name = "Fish C (Ketchikan)"
usgs = "../../../data/rivers/southeast/raw/usgs/dv_00060_2022-05-25_2022-08-08.json"
site = "15072000"
lat = 55.3916
lon = -131.1956
area_km2 = 89.6

[[gauge]]
name = "Staney"
usgs = "../../../data/rivers/southeast/raw/usgs/dv_00060_2022-05-25_2022-08-08.json"
site = "15081497"
lat = 55.8012
lon = -133.1103
area_km2 = 126.7

[[gauge]]
name = "Hatchery C"
usgs = "../../../data/rivers/southeast/raw/usgs/dv_00060_2022-05-25_2022-08-08.json"
site = "15086225"
lat = 55.9086
lon = -132.9308
area_km2 = 101.0

[[gauge]]
name = "Indian (Sitka)"
usgs = "../../../data/rivers/southeast/raw/usgs/dv_00060_2022-05-25_2022-08-08.json"
site = "15087700"
lat = 57.0532
lon = -135.3163
area_km2 = 31.3

[[gauge]]
name = "Sawmill (Sitka)"
usgs = "../../../data/rivers/southeast/raw/usgs/dv_00060_2022-05-25_2022-08-08.json"
site = "15088000"
lat = 57.0512
lon = -135.2296
area_km2 = 100.2

[temperature]
series = "../../../data/rivers/southeast/raw/usgs/dv_00010_2022-05-25_2022-08-08.json"
own = { "15015595" = 1929.5, "15041200" = 16834.9, "15057596" = 86.0, "15081497" = 126.7, "15086225" = 101.0, "15087700" = 31.3, "15088000" = 100.2 }
glacial_site = "15087700"     # Indian R at Sitka for all other rivers
non_glacial_site = "15087700"
glacial_fraction = 0.05
salinity = 0.0

[review]
zoom = [ { name = "Sitka Sound", lon = [-136.2, -134.8], lat = [56.6, 57.6] },
         { name = "Stikine + Wrangell", lon = [-133.5, -131.5], lat = [56.0, 57.2] },
         { name = "Portland Canal + Nass + Skeena", lon = [-131.5, -129.3], lat = [53.8, 56.2] },
         { name = "Juneau + Taku", lon = [-135.5, -133.5], lat = [57.8, 59.0] } ]
label_min_flow = 30

[[override]]
river = "R58.425N135.775W"
keep = true
why = "gauge Salmon (Gustavus) (15057596) matches it; below the 90 % share cut, kept so the USGS flow is used"

[[override]]
river = "R55.375N131.175W"
keep = true
why = "gauge Fish C (Ketchikan) (15072000) matches it; below the 90 % share cut, kept so the USGS flow is used"

[[override]]
river = "R55.825N133.175W"
keep = true
why = "gauge Staney (15081497) matches it; below the 90 % share cut, kept so the USGS flow is used"
```
