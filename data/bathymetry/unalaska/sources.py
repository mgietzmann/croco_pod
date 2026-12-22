"""Shared settings for the Unalaska bathymetry (sims/unalaska_2km_dec): model box, target grid, source files.
Copy of data/bathymetry/alaska_peninsula/sources.py: new box and seam zooms; same layers (raw files are hard
links to alaska_peninsula). No Bering shelf survey grid: north of the Aleutians it is ETOPO + GMRT.

Used by fetch.py (download + unzip) and stitch.py (merge into one lon/lat grid).
"""

from pathlib import Path

HERE = Path(__file__).resolve().parent
RAW = HERE / "raw"
FIGURES = HERE / "figures"
OUTPUT = HERE / "bathy.nc"

# Model box (degrees): plain lon/lat, no rotation. Unalaska tags' December 2017 positions (5-95 %: 169.1-159.7W,
# 54.2-57.6N) plus margin; south edge 52.5N so Umnak and Samalga Pass are inside (53.0N cut through them), the Pribilofs, the Pacific south of Unalaska (2026-12-17).
MODEL_BOX = {"west": -171.0, "east": -158.5, "south": 52.5, "north": 58.5}
MARGIN = 0.2
GRID_BOX = {
    "west": MODEL_BOX["west"] - MARGIN,
    "east": MODEL_BOX["east"] + MARGIN,
    "south": MODEL_BOX["south"] - MARGIN,
    "north": MODEL_BOX["north"] + MARGIN,
}
# 1.5" in latitude (46.3 m) x 3" in longitude (48.4 m at 58.5 N): near-square ~48 m cells,
# kept from the gulf grid (finest source here is 100 m). 15480 x 15120 cells, ~0.94 GB per float32 field.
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
    "unalaska_bay": (-167.2, -166.0, 53.6, 54.2),
    "akutan_unimak": (-166.2, -163.8, 53.8, 54.9),
    "umnak_samalga": (-170.5, -167.8, 52.5, 53.8),
    "pribilofs": (-170.8, -169.4, 56.4, 57.4),
}

WAYBACK = "https://web.archive.org/web/{stamp}id_/{url}"

# Downloads. sha1_b32: SHA-1 (base32) the Wayback Machine reports for that capture.
DOWNLOADS = {
    "ai": {
        # Zimmermann, Prescott & Rooper 2013 (NOAA TM AFSC-250), InPort 22164: Aleutian Islands
        # 100 m grid, 169E-161W per its record (east end Unimak). AFSC link is dead (redirect).
        "url": WAYBACK.format(
            stamp="20161212133611",
            url="http://www.afsc.noaa.gov/RACE/groundfish/bathymetry/AI_bathy.zip",
        ),
        "file": "AI_bathy.zip",
        "sha1_b32": "PAE55I5P7RZ2AI34QQWWS5AJYG5JWCLT",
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
# 15 x 15 deg tiles named by their north-west corner: these two cover GRID_BOX (171.2-158.3W, 52.3-58.7N).
ETOPO_TILES = ["N60W180", "N60W165"]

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
        # Aleutian Islands, below WGOA (WGOA is newer, 2019, and overlaps it at 161-160W).
        # ESRI grid in EPSG:3338, depth positive down, land = nodata. Its metadata states no vertical datum;
        # MLLW assumed like the other Zimmermann grids (NOS soundings). Its TIN also runs across islands
        # (Akutan, Akun, Tigalda, Ugamak, Unalaska get depths of 1-5 m instead of land), so its cells are
        # dropped wherever the layers below it (ETOPO) are land higher than 5 m (the grid's land threshold).
        "name": "ai",
        "label": "Zimmermann Aleutian Islands 100 m",
        "depth_positive_down": True,
        "zero_is_land": True,
        "datum": "MLLW",
        "drop_over_land_m": 5.0,
    },
    {
        "name": "wgoa",
        "label": "Zimmermann WGOA 100 m",
        "depth_positive_down": True,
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
