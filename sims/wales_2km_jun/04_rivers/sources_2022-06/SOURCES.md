# River sources

Built by `alligator.rivers` (0.1.0) on 2026-12-20. Design: `alligator/design/rivers.md`.

## Summary

- GloFAS river ends in the grid's box with mean >= 1 m3/s: 1189, 26691 m3/s
- kept: 227 rivers (225 by the 90% share, then overrides), GloFAS 24038 m3/s
- sources: 243, 23523 m3/s after gauges and overrides
- short channels: 20

## Overrides applied

- R54.225N129.875W: delta: chosen without the user (2026-12-20): July 2022 S < 0 (to -0.60) in 6 cells with 4,112 m3/s through one source; spread over the estuary islands and passages into Chatham Sound
- R56.675N132.275W: delta: chosen without the user (2026-12-20), Susitna precedent: the July 2022 month had S < 0 (to -1.47) in 18 cells off the Stikine flats with 4,464 m3/s through one source; spread over the flats between the mainland mouth and Dry Island / Mitkof
- R54.975N129.725W: delta: chosen without the user (2026-12-20): July 2022 S < 0 (to -1.05, 76 h) in 2 cells with 1,987 m3/s through one source; spread over Nass Bay
- R58.525N133.925W: delta: chosen without the user (2026-12-20): July 2022 S < 0 (to -0.12, 18 h) in 1 cell with 1,258 m3/s; spread over upper Taku Inlet
- R58.425N135.775W: keep: gauge Salmon (Gustavus) (15057596) matches it; below the 90 % share cut, kept so the USGS flow is used
- R55.825N133.175W: keep: gauge Staney (15081497) matches it; below the 90 % share cut, kept so the USGS flow is used
- R55.375N131.175W: keep: gauge Fish C (Ketchikan) (15072000) matches it; below the 90 % share cut, kept so the USGS flow is used

## Review items

- carved: source R54.175N129.975W (R54.175N129.975W) at (228, 258) dries in the wet_reference run: 3 cell(s) deepened to 6.72 m, to always-wet (228, 255)
- carved: source R54.975N129.725W (R54.975N129.725W 4/9) at (275, 264) dries in the wet_reference run: 1 cell(s) deepened to 7.72 m, to always-wet (275, 263)
- short channel: source R54.975N129.725W (R54.975N129.725W 1/9) at (275, 260): 1 of 2 cells
- short channel: source R56.675N132.275W (Stikine 1/13) at (363, 188): 1 of 2 cells
- short channel: source R56.675N132.275W (Stikine 2/13) at (363, 189): 0 of 2 cells
- short channel: source R56.675N132.275W (Stikine 3/13) at (363, 190): 0 of 2 cells
- short channel: source R56.675N132.275W (Stikine 4/13) at (363, 192): 1 of 2 cells
- carved: source R56.675N132.275W (Stikine 5/13) at (364, 192) dries in the wet_reference run: 1 cell(s) deepened to 4.47 m, to always-wet (363, 192)
- carved: source R56.675N132.275W (Stikine 6/13) at (365, 189) dries in the wet_reference run: 4 cell(s) deepened to 6.90 m, to always-wet (363, 191)
- short channel: source R56.675N132.275W (Stikine 6/13) at (365, 189): 0 of 2 cells
- carved: source R56.675N132.275W (Stikine 7/13) at (365, 191) dries in the wet_reference run: 2 cell(s) deepened to 6.90 m, to always-wet (363, 191)
- carved: source R56.675N132.275W (Stikine 8/13) at (366, 189) dries in the wet_reference run: 5 cell(s) deepened to 6.90 m, to always-wet (363, 191)
- carved: source R56.675N132.275W (Stikine 9/13) at (366, 191) dries in the wet_reference run: 3 cell(s) deepened to 6.90 m, to always-wet (363, 191)
- carved: source R56.675N132.275W (Stikine 10/13) at (367, 189) dries in the wet_reference run: 6 cell(s) deepened to 6.90 m, to always-wet (363, 191)
- carved: source R56.675N132.275W (Stikine 11/13) at (367, 190) dries in the wet_reference run: 5 cell(s) deepened to 6.90 m, to always-wet (363, 191)
- carved: source R58.525N133.925W (Taku 6/7) at (464, 144) dries in the wet_reference run: 2 cell(s) deepened to 8.92 m, to always-wet (462, 144)
- carved: source R58.525N133.925W (Taku 5/7) at (463, 145) dries in the wet_reference run: 1 cell(s) deepened to 3.95 m, to always-wet (462, 145)
- short channel: source R54.225N129.875W (R54.225N129.875W 2/24) at (223, 255): 1 of 2 cells
- carved: source R54.225N129.875W (R54.225N129.875W 3/24) at (223, 258) dries in the wet_reference run: 2 cell(s) deepened to 4.71 m, to always-wet (222, 257)
- short channel: source R54.225N129.875W (R54.225N129.875W 5/24) at (224, 255): 1 of 2 cells
- carved: source R54.225N129.875W (R54.225N129.875W 6/24) at (224, 258) dries in the wet_reference run: 3 cell(s) deepened to 4.71 m, to always-wet (222, 257)
- short channel: source R54.225N129.875W (R54.225N129.875W 8/24) at (225, 255): 1 of 2 cells
- carved: source R54.225N129.875W (R54.225N129.875W 9/24) at (225, 258) dries in the wet_reference run: 4 cell(s) deepened to 4.71 m, to always-wet (222, 257)
- short channel: source R54.225N129.875W (R54.225N129.875W 10/24) at (226, 252): 1 of 2 cells
- short channel: source R54.225N129.875W (R54.225N129.875W 11/24) at (226, 255): 0 of 2 cells
- carved: source R54.225N129.875W (R54.225N129.875W 12/24) at (226, 257) dries in the wet_reference run: 3 cell(s) deepened to 6.33 m, to always-wet (227, 255)
- short channel: source R54.225N129.875W (R54.225N129.875W 12/24) at (226, 257): 0 of 2 cells
- carved: source R54.225N129.875W (R54.225N129.875W 13/24) at (226, 258) dries in the wet_reference run: 4 cell(s) deepened to 6.33 m, to always-wet (227, 255)
- carved: source R54.225N129.875W (R54.225N129.875W 14/24) at (227, 258) dries in the wet_reference run: 3 cell(s) deepened to 6.33 m, to always-wet (227, 255)
- carved: source R54.225N129.875W (R54.225N129.875W 16/24) at (228, 256) dries in the wet_reference run: 1 cell(s) deepened to 6.72 m, to always-wet (228, 255)
- carved: source R54.225N129.875W (R54.225N129.875W 17/24) at (228, 257) dries in the wet_reference run: 2 cell(s) deepened to 6.72 m, to always-wet (228, 255)
- short channel: source R54.225N129.875W (R54.225N129.875W 19/24) at (229, 254): 1 of 2 cells
- short channel: source R54.225N129.875W (R54.225N129.875W 20/24) at (231, 253): 0 of 2 cells
- carved: source R58.525N133.925W (Taku 7/7) at (464, 145) dries in the wet_reference run: 2 cell(s) deepened to 3.95 m, to always-wet (462, 145)
- end cell far from model water: R55.475N129.475W (R55.475N129.475W) 33.3 km from its coastal cell (304, 261)
- end cell far from model water: R55.475N129.425W (R55.475N129.425W) 36.4 km from its coastal cell (304, 261)
- end cell far from model water: R54.625N129.875W (R54.625N129.875W) 25.8 km from its coastal cell (266, 256)
- short channel: source R53.375N128.525W (R53.375N128.525W) at (190, 304): 0 of 2 cells
- carved: source R56.375N131.975W (R56.375N131.975W) at (354, 203) dries in the wet_reference run: 1 cell(s) deepened to 5.15 m, to always-wet (353, 203)
- short channel: source R58.975N136.525W (R58.975N136.525W) at (498, 72): 0 of 2 cells
- short channel: source R55.425N129.875W (R55.425N129.875W) at (302, 261): 1 of 2 cells
- end cell far from model water: R54.525N129.975W (R54.525N129.975W) 28.8 km from its coastal cell (254, 249)
- end cell far from model water: R54.475N129.975W (R54.475N129.975W) 30.2 km from its coastal cell (254, 249)
- carved: source R53.575N129.575W (R53.575N129.575W) at (193, 276) dries in the wet_reference run: 3 cell(s) deepened to 4.91 m, to always-wet (191, 277)
- carved: source R58.475N135.825W (R58.475N135.825W) at (473, 91) dries in the wet_reference run: 1 cell(s) deepened to 15.00 m, to always-wet (473, 90)
- end cell far from model water: R53.675N132.325W (R53.675N132.325W) 28.1 km from its coastal cell (203, 206)
- carved: source R53.675N132.225W (R53.675N132.225W) at (203, 206) dries in the wet_reference run: 2 cell(s) deepened to 7.75 m, to always-wet (203, 208)
- carved: source R58.025N135.925W (R58.025N135.925W) at (443, 93) dries in the wet_reference run: 1 cell(s) deepened to 2.18 m, to always-wet (442, 93)
- carved: source R57.925N134.325W (R57.925N134.325W) at (439, 137) dries in the wet_reference run: 1 cell(s) deepened to 6.94 m, to always-wet (439, 138)
- end cell far from model water: R53.725N132.425W (R53.725N132.425W) 33.6 km from its coastal cell (194, 182)
- carved: source R56.175N131.475W (R56.175N131.475W) at (344, 216) dries in the wet_reference run: 1 cell(s) deepened to 7.36 m, to always-wet (344, 215)
- carved: source R55.575N133.125W (R55.575N133.125W) at (310, 171) dries in the wet_reference run: 1 cell(s) deepened to 2.67 m, to always-wet (310, 170)
- short channel: source R58.975N136.575W (R58.975N136.575W) at (498, 71): 0 of 2 cells
- short channel: source R53.475N128.525W (R53.475N128.525W) at (192, 304): 0 of 2 cells
- short channel: source R58.975N135.425W (R58.975N135.425W) at (499, 105): 0 of 2 cells
- override R54.225N129.875W: delta: chosen without the user (2026-12-20): July 2022 S < 0 (to -0.60) in 6 cells with 4,112 m3/s through one source; spread over the estuary islands and passages into Chatham Sound
- override R56.675N132.275W: delta: chosen without the user (2026-12-20), Susitna precedent: the July 2022 month had S < 0 (to -1.47) in 18 cells off the Stikine flats with 4,464 m3/s through one source; spread over the flats between the mainland mouth and Dry Island / Mitkof
- override R54.975N129.725W: delta: chosen without the user (2026-12-20): July 2022 S < 0 (to -1.05, 76 h) in 2 cells with 1,987 m3/s through one source; spread over Nass Bay
- override R58.525N133.925W: delta: chosen without the user (2026-12-20): July 2022 S < 0 (to -0.12, 18 h) in 1 cell with 1,258 m3/s; spread over upper Taku Inlet
- override R58.425N135.775W: keep: gauge Salmon (Gustavus) (15057596) matches it; below the 90 % share cut, kept so the USGS flow is used
- override R55.825N133.175W: keep: gauge Staney (15081497) matches it; below the 90 % share cut, kept so the USGS flow is used
- override R55.375N131.175W: keep: gauge Fish C (Ketchikan) (15072000) matches it; below the 90 % share cut, kept so the USGS flow is used

## Inputs

| file | bytes | SHA-256 |
|---|---|---|
| `/workspaces/croco_pod/sims/wales_2km_jun/00_grid_rest/croco_grd.nc` | 18430470 | `18f864346bcd6b15d22399b8727d24746c9fc7757f02761debb052dcd267d1cc` |
| `/workspaces/croco_pod/sims/wales_2km_jun/02_currents/croco_ini_mercator_Y2022M06.nc` | 122576713 | `5755465854cfa72ab8aecbc06b867284a631ef57c505e6c92cf2ff53d729b74d` |
| `/workspaces/croco_pod/data/rivers/southeast/raw/glofas/glofas_v4_jun-jul2022_ALL.nc` | 5810473 | `8388f0f88096d5f2cd2703780cf61e407936ec0d60e5dd8479d5dc2051e4752f` |
| `/workspaces/croco_pod/data/rivers/gulf_of_alaska/raw/glofas_aux/ldd_glofas_v4_0.nc` | 21695538 | `d42e7b02ffcdf190e06de60b64e83b6d4640f3c1a3db570f6299efe463fa06f5` |
| `/workspaces/croco_pod/data/rivers/gulf_of_alaska/raw/glofas_aux/uparea_glofas_v4_0.nc` | 86495717 | `e0a90c2f5bc43092241b122317412e6e64b791cba17f35b9b9e5e4ece89be198` |
| `/workspaces/croco_pod/data/rivers/gulf_of_alaska/glacier_fraction_glofas.nc` | 1511712 | `95ae8fbfd80b576dae05f730daffd1d24b51738ede6b40f20049a3f3071a7443` |
| `/workspaces/croco_pod/data/rivers/southeast/raw/usgs/dv_00060_2022-05-25_2022-08-08.json` | 127622 | `a826a7e1a919377be45458431080f7ae63204204addcbfacae0fe7a929c4ab0c` |
| `/workspaces/croco_pod/data/rivers/southeast/raw/usgs/dv_00010_2022-05-25_2022-08-08.json` | 255759 | `260a88f2a456c9554a07db4a2aa51ffebe91303eb5f7907e48475bc7cb95ad3f` |

## Config (`/workspaces/croco_pod/sims/wales_2km_jun/04_rivers/rivers.toml`)

```toml
# croco-rivers config for wales_2km_jun (June 2022), adapted from sims/yakutat_2km_apr/04_rivers/rivers.toml.
# Chosen without the user, following the peninsula/Yakutat decisions (for review): GloFAS everywhere; USGS flow replaces
# it at the Alaska gauges with complete June-July 2022 data (BC rivers such as the Nass and Skeena stay on GloFAS).
# Left out: Tyee Lk outlet (hydro, 0 flow), Sawmill C below tailrace (same river as 15088000), Lemon C (missing days),
# Leask C, Twelvemile C and Greens C (under 26 km2, below what GloFAS resolves).
# Antler R (lake outlet, 9 m3/s) left out: it matched the whole Berners Bay river (GloFAS 169 m3/s). Areas from site_info.rdb (sq mi x 2.59).
# Temperature: each gauge with a daily-mean temperature series drives its own river; every other river uses
# Indian R at Sitka (no glacial split: the glacier-fraction file ends at 136W / 52N and has no BC glaciers).
grid = "../00_grid_rest/croco_grd.nc"
initial = "../02_currents/croco_ini_mercator_Y2022M06.nc"
glofas = "../../../data/rivers/southeast/raw/glofas/glofas_v4_jun-jul2022_ALL.nc"
ldd = "../../../data/rivers/gulf_of_alaska/raw/glofas_aux/ldd_glofas_v4_0.nc"        # global
uparea = "../../../data/rivers/gulf_of_alaska/raw/glofas_aux/uparea_glofas_v4_0.nc"  # global
glacier = "../../../data/rivers/gulf_of_alaska/glacier_fraction_glofas.nc"  # unused in effect (one temperature site)
start = "2022-05-31"          # records from the day before the run
end = "2022-07-01"
select_period = ["2022-06-01", "2022-06-30"]   # mean flow used to rank rivers
share = 0.90
origin = "1900-01-01"
channel_cells = 2
channel_min_depth = 2.0       # m
extend_days = 2
wet_reference = "../03_atmosphere/03a_atmosphere/croco_surf.nc"   # hourly zeta of the 3-day no-river run
carve_max_cells = 32

[[gauge]]
name = "Salmon (Hyder)"
usgs = "../../../data/rivers/southeast/raw/usgs/dv_00060_2022-05-25_2022-08-08.json"
site = "15008000"
lat = 56.0261
lon = -130.0653
area_km2 = 277.1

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
own = { "15008000" = 277.1, "15015595" = 1929.5, "15041200" = 16834.9, "15057596" = 86.0, "15081497" = 126.7, "15086225" = 101.0, "15087700" = 31.3, "15088000" = 100.2 }
glacial_site = "15087700"     # Indian R at Sitka for all other rivers
non_glacial_site = "15087700"
glacial_fraction = 0.05
salinity = 0.0

[[override]]
river = "R56.675N132.275W"    # Stikine
delta = { lon = [-132.55, -132.25], lat = [56.52, 56.75] }
why = "chosen without the user (2026-12-20), Susitna precedent: the July 2022 month had S < 0 (to -1.47) in 18 cells off the Stikine flats with 4,464 m3/s through one source; spread over the flats between the mainland mouth and Dry Island / Mitkof"

[[override]]
river = "R54.225N129.875W"    # Skeena
delta = { lon = [-130.32, -130.05], lat = [54.00, 54.27] }
why = "chosen without the user (2026-12-20): July 2022 S < 0 (to -0.60) in 6 cells with 4,112 m3/s through one source; spread over the estuary islands and passages into Chatham Sound"

[[override]]
river = "R54.975N129.725W"    # Nass
delta = { lon = [-130.05, -129.85], lat = [54.92, 55.03] }
why = "chosen without the user (2026-12-20): July 2022 S < 0 (to -1.05, 76 h) in 2 cells with 1,987 m3/s through one source; spread over Nass Bay"

[[override]]
river = "R58.525N133.925W"    # Taku
delta = { lon = [-134.12, -133.90], lat = [58.28, 58.45] }
why = "chosen without the user (2026-12-20): July 2022 S < 0 (to -0.12, 18 h) in 1 cell with 1,258 m3/s; spread over upper Taku Inlet"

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
