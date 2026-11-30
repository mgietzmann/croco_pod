"""Shared settings for the gulf bathymetry: model box, target grid, source files.

Used by fetch.py (download + unzip) and stitch.py (merge into one lon/lat grid).
"""

from pathlib import Path

HERE = Path(__file__).resolve().parent
RAW = HERE / "raw"
FIGURES = HERE / "figures"
OUTPUT = HERE / "gulf_bathy.nc"

# Model box (degrees): plain lon/lat, no rotation. South edge 54.0N puts >= ~0.6 deg of water
# deeper than 4000 m along the whole south edge (4000 m is reached at 54.61N at 156W); north
# edge clears the head of Knik Arm (61.5N). The stitched grid adds MARGIN on every side, so
# make_grid.py's averaging has data past the model edges.
MODEL_BOX = {"west": -156.0, "east": -144.0, "south": 54.0, "north": 61.7}
MARGIN = 0.2
GRID_BOX = {
    "west": MODEL_BOX["west"] - MARGIN,
    "east": MODEL_BOX["east"] + MARGIN,
    "south": MODEL_BOX["south"] - MARGIN,
    "north": MODEL_BOX["north"] + MARGIN,
}
# 1.5" in latitude (46.3 m) x 3" in longitude (48.4 m at 58.5 N): near-square ~48 m cells,
# so the 50 m Cook Inlet grid keeps its detail. 14880 x 19440 cells, ~1.2 GB per float32 field.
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
    "lower_cook_inlet": (-153.6, -150.6, 58.4, 59.4),
    "prince_william_sound": (-148.5, -145.5, 60.2, 61.2),
    "kodiak_shelikof": (-155.0, -151.0, 56.8, 58.4),
}

WAYBACK = "https://web.archive.org/web/{stamp}id_/{url}"

# Downloads. sha1_b32: SHA-1 (base32) the Wayback Machine reports for that capture.
DOWNLOADS = {
    "cook": {
        "url": WAYBACK.format(
            stamp="20140707020952",
            url="http://www.afsc.noaa.gov/RACE/groundfish/bathymetry/Cook_bathymetry_grid.zip",
        ),
        "file": "Cook_bathymetry_grid.zip",
        "sha1_b32": "6YLUH5PT3QXVJTHRDZWI5HG3LWXQIW4M",
    },
    "cgoa": {
        "url": WAYBACK.format(
            stamp="20150107043209",
            url="http://www.afsc.noaa.gov/RACE/groundfish/Bathymetry/CGOA_bathymetry_grid.zip",
        ),
        "file": "CGOA_bathymetry_grid.zip",
        "sha1_b32": "2OE5R2ETZD2564EXIE3RYGDPBQ2MZNVB",
    },
    "wgoa": {
        # Supplement of Zimmermann et al. 2019, Geosciences 9(10):409. Only the inner
        # WGOA_bathy_geotiff.zip is unpacked.
        "url": "https://www.mdpi.com/2076-3263/9/10/409/s1",
        "file": "geosciences-09-00409-s001.zip",
        "inner": "WGOA_bathy_geotiff.zip",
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
# 15 x 15 deg tiles named by their north-west corner: these four cover GRID_BOX.
ETOPO_TILES = ["N60W165", "N60W150", "N75W165", "N75W150"]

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
    {
        "name": "wgoa",
        "label": "Zimmermann WGOA 100 m",
        "depth_positive_down": True,
        "datum": "MLLW",
    },
    {
        "name": "cook",
        "label": "Zimmermann Cook Inlet 50 m",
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
