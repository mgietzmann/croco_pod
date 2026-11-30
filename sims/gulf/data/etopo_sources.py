"""Map which dataset each ETOPO 2022 cell came from (its source-ID tiles), with the
Zimmermann grids' coverage on top, and count the sources inside each Zimmermann grid.

Source IDs from the ETOPO 2022 User Guide v1.2, section 5 (pp. 6-7).
Needs raw/ filled by fetch.py. Usage: python etopo_sources.py
-> figures/etopo_sources.png, etopo_sources.txt
"""

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import rasterio
from matplotlib.colors import ListedColormap
from rasterio.merge import merge
from rasterio.warp import Resampling, reproject

from sources import FIGURES, GRID_BOX, HERE, LAYERS, RAW
from stitch import read_source

SID_NAMES = {
    1: "GEBCO 2022",
    4: "NOAA Regional DEMs",
    5: "GMRT v4.0 (multibeam)",
    9: "Copernicus DEM (land)",
    10: "FABDEM (land)",
    13: "CUDEM (NOAA coastal DEMs)",
}
SID_COLORS = {1: "0.75", 4: "tab:purple", 5: "tab:green", 9: "wheat", 10: "tan", 13: "tab:red"}
ZIMMERMANN = {"cgoa": "tab:blue", "wgoa": "tab:orange", "cook": "k"}
BOUNDS = (GRID_BOX["west"], GRID_BOX["south"], GRID_BOX["east"], GRID_BOX["north"])


def etopo_layer(folder: str, pattern: str):
    """Mosaic of the ETOPO tiles in raw/<folder> cut to the grid box."""
    files = sorted((RAW / folder).glob(pattern))
    data, transform = merge([str(f) for f in files], bounds=BOUNDS)
    return data[0], transform


def coverage(name: str, shape, transform) -> np.ndarray:
    """True where a Zimmermann grid has data, on the ETOPO 15" cells (nearest)."""
    layer = next(lay for lay in LAYERS if lay["name"] == name)
    out = np.zeros(shape, np.uint8)
    path = next((RAW / name / "grid").glob("**/hdr.adf"), None) or next(
        (RAW / name / "grid").glob("**/*.tif")
    )
    with rasterio.open(path) as src:
        valid = np.isfinite(read_source(src, layer.get("zero_is_land", False)))
        reproject(
            valid.astype(np.uint8),
            out,
            src_transform=src.transform,
            src_crs=src.crs,
            dst_transform=transform,
            dst_crs="EPSG:4326",
            resampling=Resampling.nearest,
        )
    return out.astype(bool)


def share_table(sid, wet, covers) -> str:
    lines = ["ETOPO source of wet cells (elevation < 0), % of cells:"]
    regions = {"whole box": np.ones_like(wet)} | covers
    for region, mask in regions.items():
        m = wet & mask
        ids, counts = np.unique(sid[m], return_counts=True)
        parts = [
            f"{SID_NAMES.get(int(i), i)} {100 * c / m.sum():.1f}"
            for i, c in sorted(zip(ids, counts), key=lambda t: -t[1])
        ]
        lines.append(f"  {region} ({m.sum():,} cells): " + "; ".join(parts))
    return "\n".join(lines)


def plot(sid, elev, covers, transform):
    ny, nx = sid.shape
    lon = transform.c + (np.arange(nx) + 0.5) * transform.a
    lat = transform.f + (np.arange(ny) + 0.5) * transform.e
    ids = sorted(SID_NAMES)
    index = np.full(sid.shape, np.nan)
    for k, i in enumerate(ids):
        index[sid == i] = k
    fig, ax = plt.subplots(figsize=(12, 8))
    cmap = ListedColormap([SID_COLORS[i] for i in ids])
    im = ax.pcolormesh(lon, lat, index, cmap=cmap, vmin=-0.5, vmax=len(ids) - 0.5, shading="auto")
    ax.contour(lon, lat, elev, levels=[-1000, -200], colors="w", linewidths=0.5)
    for name, color in ZIMMERMANN.items():
        ax.contour(lon, lat, covers[name].astype(float), levels=[0.5], colors=color, linewidths=1.5)
        ax.plot([], [], color=color, label=f"Zimmermann {name} coverage")
    cb = fig.colorbar(im, ticks=range(len(ids)))
    cb.ax.set_yticklabels([SID_NAMES[i] for i in ids])
    ax.legend(loc="lower right")
    ax.set_title("ETOPO 2022 source of each cell (white: 200 and 1000 m isobaths)")
    FIGURES.mkdir(exist_ok=True)
    fig.savefig(FIGURES / "etopo_sources.png", dpi=140)
    plt.close(fig)


def main() -> None:
    sid, transform = etopo_layer("etopo_sid", "*_sid.tif")
    elev, _ = etopo_layer("etopo", "*_surface.tif")
    covers = {name: coverage(name, sid.shape, transform) for name in ZIMMERMANN}
    table = share_table(sid, elev < 0, covers)
    (HERE / "etopo_sources.txt").write_text(table + "\n")
    print(table)
    plot(sid, elev, covers, transform)
    print(f"wrote {FIGURES / 'etopo_sources.png'}")


if __name__ == "__main__":
    main()
