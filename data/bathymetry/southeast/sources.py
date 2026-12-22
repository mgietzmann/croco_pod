"""Shared settings for the Southeast Alaska / northern BC bathymetry (sims/sitka_2km_jul, sims/wales_2km_jun):
model box, target grid, source files. Copy of data/bathymetry/yakutat/sources.py: new box, ETOPO tiles and seam
zooms. CGOA reaches only the outer coast north of ~56.5N; the rest is ETOPO 2022 (+ GMRT multibeam cells).
Raw CGOA and the N60W150 tiles are hard links to gulf_of_alaska; N60W135 is downloaded here.

Used by fetch.py (download + unzip) and stitch.py (merge into one lon/lat grid).
"""

from pathlib import Path

HERE = Path(__file__).resolve().parent
RAW = HERE / "raw"
FIGURES = HERE / "figures"
OUTPUT = HERE / "bathy.nc"

# Model box (degrees): plain lon/lat, no rotation. Union of the Sitka tags' July 2022 positions (5-95 %:
# 137.8-129.8W, 51.6-58.5N) and the Wales tags' June 2022 positions (134.1-129.1W, 50.7-55.1N), plus margin (2026-12-17).
MODEL_BOX = {"west": -139.0, "east": -128.5, "south": 50.0, "north": 59.0}
MARGIN = 0.2
GRID_BOX = {
    "west": MODEL_BOX["west"] - MARGIN,
    "east": MODEL_BOX["east"] + MARGIN,
    "south": MODEL_BOX["south"] - MARGIN,
    "north": MODEL_BOX["north"] + MARGIN,
}
# 1.5" in latitude (46.3 m) x 3" in longitude (48.4 m at 58.5 N): near-square ~48 m cells,
# kept from the gulf grid (finest source here is 100 m). 13080 x 22560 cells, ~1.2 GB per float32 field.
DLAT = 1.5 / 3600.0
DLON = 3.0 / 3600.0

# Seams: a higher-priority source is never changed; the layer below it is bent to meet it.
# The mismatch at the seam is split into a smooth part (Gaussian, SEAM_SMOOTH_M), faded out
# over SEAM_FADE_M, and the small-scale rest, faded out over SEAM_SHORT_M.
SEAM_FADE_M = 15_000.0
SEAM_SMOOTH_M = 2_000.0
SEAM_SHORT_M = 1_000.0

# Zoomed hillshade figures of seams: name -> (west, east, south, north).
SEAM_ZOOMS = {
    "sitka_sound": (-136.0, -135.0, 56.8, 57.4),
    "clarence_strait": (-133.5, -131.0, 54.6, 56.4),
    "dixon_hecate": (-133.5, -130.0, 53.0, 55.0),
}

WAYBACK = "https://web.archive.org/web/{stamp}id_/{url}"

# Downloads. sha1_b32: SHA-1 (base32) the Wayback Machine reports for that capture.
DOWNLOADS = {
    "cgoa": {
        "url": WAYBACK.format(
            stamp="20150107043209",
            url="http://www.afsc.noaa.gov/RACE/groundfish/Bathymetry/CGOA_bathymetry_grid.zip",
        ),
        "file": "CGOA_bathymetry_grid.zip",
        "sha1_b32": "2OE5R2ETZD2564EXIE3RYGDPBQ2MZNVB",
    },
}
ETOPO_URL = (
    "https://www.ngdc.noaa.gov/mgg/global/relief/ETOPO2022/data/15s/"
    "15s_surface_elev_gtif/ETOPO_2022_v1_15s_{tile}_surface.tif"
)
# Source-ID tiles: for every ETOPO cell, the ID of the dataset its value came from.
ETOPO_SID_URL = (
    "https://www.ngdc.noaa.gov/mgg/global/relief/ETOPO2022/data/15s/"
    "15s_surface_sid_gtif/ETOPO_2022_v1_15s_{tile}_surface_sid.tif"
)
# 15 x 15 deg tiles named by their north-west corner: these two cover GRID_BOX (139.2-128.3W, 49.8-59.2N).
ETOPO_TILES = ["N60W150", "N60W135"]

# NOAA CO-OPS tidal datums (National Tidal Datum Epoch values per station), used to move the
# Zimmermann grids from MLLW to MSL. The station list is every station with datums in GRID_BOX.
COOPS_STATIONS_URL = (
    "https://api.tidesandcurrents.noaa.gov/mdapi/prod/webapi/stations.json?type=datums"
)
COOPS_DATUMS_URL = (
    "https://api.tidesandcurrents.noaa.gov/mdapi/prod/webapi/stations/{id}/datums.json?units=metric"
)

# Merge order, lowest priority first. Each later source overwrites the ones before it
# where it has data (blended over FEATHER_M at its edges).
# depth_positive_down: True = file stores depth (m, down); False = elevation (m, up).
# zero_is_land: the CGOA and Cook Inlet grids store land as -0.0 instead of nodata (14.5 M
# and 19.6 M cells; real intertidal values are clearly non-zero), so |value| < 1e-6 is dropped.
# datum "MLLW": depths below mean lower low water; stitch.py moves them to mean sea level with
# the MSL - MLLW field from tides.py. Cook Inlet and WGOA state MLLW; CGOA doesn't (assumed).
LAYERS = [
    {"name": "etopo", "label": "ETOPO 2022 15s", "depth_positive_down": False},
    {
        "name": "cgoa",
        "label": "Zimmermann CGOA 100 m",
        "depth_positive_down": True,
        "zero_is_land": True,
        "datum": "MLLW",
    },
    # Measured beats interpolated: where ETOPO's value comes from GMRT multibeam (source ID 5,
    # ETOPO 2022 User Guide v1.2 p. 6) it goes on top of the Zimmermann grids.
    {
        "name": "gmrt",
        "label": "ETOPO cells from GMRT multibeam",
        "depth_positive_down": False,
        "etopo_sid": 5,
    },
]
