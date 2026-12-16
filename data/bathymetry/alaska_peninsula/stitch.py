"""Stitch the downloaded bathymetry sources into one lon/lat grid: bathy.nc.

Steps (details in NOTES.md):
1. Warp every source onto one regular lon/lat grid (sources.py: GRID_BOX, DLON, DLAT).
2. Convert to elevation (m, positive up; ocean negative), the convention make_grid.py's
   "gebco" reader expects.
3. Start from ETOPO (covers everything) and lay each higher-priority source on top. The new
   source is used unchanged; the layer below is bent to meet it at the seam (seam_correction).
4. Write bathy.nc, figures/ and report.txt (source mismatch and seam slope checks).

Needs raw/ filled by fetch.py. Usage: python stitch.py
"""

from pathlib import Path

import numpy as np
import rasterio
import xarray as xr
from rasterio.transform import from_origin
from rasterio.warp import Resampling, reproject
from scipy.ndimage import binary_erosion, distance_transform_edt, gaussian_filter, zoom

from sources import (
    DLAT,
    DLON,
    FIGURES,
    GRID_BOX,
    HERE,
    LAYERS,
    OUTPUT,
    RAW,
    SEAM_FADE_M,
    SEAM_SHORT_M,
    SEAM_SMOOTH_M,
    SEAM_ZOOMS,
)

DST_CRS = "EPSG:4326"
COARSE = 16  # the smooth part of the seam correction is computed on 16 x 16 blocks (~770 m)
PLOT_STEP = 16  # whole-domain figures use every 16th cell (~770 m)
# Seam slope check: bands measured from a source's edge, open water only (> 1 km from land).
SEAM_BAND_M = 500.0
FAR_BAND_M = (3_000.0, 10_000.0)
LAND_CLEAR_M = 1_000.0


class Grid:
    """The stitched lon/lat grid, stored north-up (row 0 = northernmost)."""

    def __init__(self):
        self.nx = round((GRID_BOX["east"] - GRID_BOX["west"]) / DLON)
        self.ny = round((GRID_BOX["north"] - GRID_BOX["south"]) / DLAT)
        self.shape = (self.ny, self.nx)
        self.transform = from_origin(GRID_BOX["west"], GRID_BOX["north"], DLON, DLAT)
        self.lon = GRID_BOX["west"] + (np.arange(self.nx) + 0.5) * DLON
        self.lat = GRID_BOX["north"] - (np.arange(self.ny) + 0.5) * DLAT
        self.dy = DLAT * 111_320.0
        self.dx = DLON * 111_320.0 * np.cos(np.deg2rad(self.lat.mean()))
        self.spacing = (self.dy, self.dx)


def source_files(name: str) -> list:
    """Raster file(s) fetch.py unpacked for one source."""
    patterns = {
        "etopo": "etopo/*.tif",
        "cgoa": "cgoa/grid/**/hdr.adf",
        "ai": "ai/grid/**/hdr.adf",
        "wgoa": "wgoa/grid/**/*.tif",
        "gmrt": "etopo/*.tif",  # ETOPO tiles, kept only where their source ID says GMRT
    }
    files = sorted(RAW.glob(patterns[name]))
    if not files:
        raise SystemExit(f"no raster found for {name} under {RAW} (run fetch.py)")
    return files


def read_source(src, zero_is_land: bool, etopo_sid: int | None = None) -> np.ndarray:
    """Band 1 as float32 with NaN for no data.

    zero_is_land: also drop land stored as -0.0. etopo_sid: keep only the ETOPO cells whose
    source-ID tile (raw/etopo_sid/, same name + _sid) has this value.
    """
    data = src.read(1, masked=True).astype(np.float32).filled(np.nan)
    data[np.abs(data) > 1e20] = np.nan  # ESRI float nodata, in case it isn't flagged
    if zero_is_land:
        data[np.abs(data) < 1e-6] = np.nan
    if etopo_sid is not None:
        sid_path = RAW / "etopo_sid" / Path(src.name).name.replace(".tif", "_sid.tif")
        with rasterio.open(sid_path) as sid_src:
            data[sid_src.read(1) != etopo_sid] = np.nan
    return data


def warp(layer: dict, grid: Grid) -> np.ndarray:
    """Warp a source onto the grid (bilinear); NaN where it has no data.

    Bilinear for all: the target cells (~48 m) are as fine as or finer than every source,
    so there is nothing to average, and nearest-neighbour would make 100 m stair steps.
    """
    out = np.full(grid.shape, np.nan, dtype=np.float32)
    for path in source_files(layer["name"]):
        with rasterio.open(path) as src:
            reproject(
                source=read_source(src, layer.get("zero_is_land", False), layer.get("etopo_sid")),
                destination=out,
                src_transform=src.transform,
                src_crs=src.crs,
                src_nodata=np.nan,
                dst_transform=grid.transform,
                dst_crs=DST_CRS,
                dst_nodata=np.nan,
                init_dest_nodata=False,  # several ETOPO tiles fill the same array
                resampling=Resampling.bilinear,
            )
    return out


def to_elevation(values: np.ndarray, layer: dict) -> np.ndarray:
    """Convert to elevation (positive up), checking the sign convention is as expected."""
    if not layer["depth_positive_down"]:
        return values
    median = np.nanmedian(values)
    if median <= 0:
        raise SystemExit(f"{layer['name']}: median {median:.1f} m, expected depths > 0")
    return -values


def cosine_taper(dist: np.ndarray, width: float) -> np.ndarray:
    """1 at dist 0, 0 from dist >= width, flat at both ends (adds no slope kink)."""
    t = 0.5 * (1.0 + np.cos(np.pi * np.minimum(dist, width) / width))
    return t.astype(np.float32)


def smooth_coarse(field: np.ndarray, grid: Grid) -> np.ndarray:
    """Gaussian-smooth a field on COARSE x COARSE blocks, back to full size bilinearly."""
    ny, nx = field.shape
    py, px = -ny % COARSE, -nx % COARSE
    padded = np.pad(field, ((0, py), (0, px)), mode="edge")
    blocks = padded.reshape(padded.shape[0] // COARSE, COARSE, -1, COARSE).mean(axis=(1, 3))
    sigma = SEAM_SMOOTH_M / (COARSE * min(grid.spacing))
    smooth = gaussian_filter(blocks, sigma=sigma, mode="nearest")
    return zoom(smooth, COARSE, order=1, grid_mode=True, mode="nearest")[:ny, :nx]


def seam_correction(new, merged, valid, grid: Grid):
    """Correction (m) that bends `merged` to meet `new` along the new source's edge.

    The mismatch D = new - merged is taken on the new source's edge cells (both wet) and
    carried outward to every cell from its nearest edge cell. Its smooth part fades out over
    SEAM_FADE_M, the small-scale rest over SEAM_SHORT_M. Returns (correction, mismatch D).
    """
    edge = valid & ~binary_erosion(valid, border_value=1)
    seam = edge & (new < 0) & (merged < 0)
    if not seam.any():
        return np.zeros(grid.shape, np.float32), np.array([], np.float32)
    mismatch = np.where(seam, new - merged, 0).astype(np.float32)
    idx = distance_transform_edt(~seam, return_distances=False, return_indices=True)
    carried = mismatch[idx[0], idx[1]]
    del idx
    smooth = smooth_coarse(carried, grid)
    dist = distance_transform_edt(~valid, sampling=grid.spacing).astype(np.float32)
    corr = cosine_taper(dist, SEAM_FADE_M) * smooth
    corr += cosine_taper(dist, SEAM_SHORT_M) * (carried - smooth)
    corr[valid | (merged >= 0)] = 0.0  # never touch the new source or land
    return corr, mismatch[seam]


def slope_percent(elev: np.ndarray, grid: Grid) -> np.ndarray:
    gy, gx = np.gradient(elev, grid.dy, grid.dx)
    return (100.0 * np.hypot(gx, gy)).astype(np.float32)


def seam_check(new, before, after, valid, grid: Grid) -> str:
    """Slope (%) near the open-water seam: naive overlay vs bent, and far from the seam."""
    wet = after < 0
    clear = distance_transform_edt(before < 0, sampling=grid.spacing) > LAND_CLEAR_M
    d_in = distance_transform_edt(valid, sampling=grid.spacing)
    d_out = distance_transform_edt(~valid, sampling=grid.spacing)
    seam = wet & clear & (np.maximum(d_in, d_out) <= SEAM_BAND_M)
    lo, hi = FAR_BAND_M
    inside = wet & clear & valid & (d_in >= lo) & (d_in <= hi)
    outside = wet & clear & ~valid & (d_out >= lo) & (d_out <= hi)
    naive = slope_percent(np.where(valid, new, before), grid)
    bent = slope_percent(after, grid)
    rows = [
        ("seam, naive overlay", naive, seam),
        ("seam, bent (used)", bent, seam),
        ("3-10 km inside", bent, inside),
        ("3-10 km outside", bent, outside),
    ]
    lines = []
    for label, slope, mask in rows:
        s = slope[mask]
        p50, p99 = np.percentile(s, [50, 99]) if s.size else (np.nan, np.nan)
        lines.append(f"    slope {label:<20} median {p50:6.2f} %  p99 {p99:6.2f} %  ({s.size:,})")
    return "\n".join(lines)


def mismatch_line(label: str, d: np.ndarray) -> str:
    if not d.size:
        return f"  mismatch at seam: none ({label})"
    p5, p50, p95 = np.percentile(d, [5, 50, 95])
    return (
        f"  mismatch at seam (new - below, {d.size:,} edge cells): "
        f"median {p50:+.1f} m, 5-95% {p5:+.1f} to {p95:+.1f} m"
    )


def add_layer(k, layer, merged, state, grid: Grid):
    """Lay one source on top of `merged`; update state (source, correction, report, diffs)."""
    print(f"layer {layer['name']}")
    new = to_elevation(warp(layer, grid), layer)
    if layer.get("datum") == "MLLW":
        new -= state["msl_minus_mllw"]  # MLLW lies below MSL: depths below MSL are larger
    land_m = layer.get("drop_over_land_m")
    if land_m is not None:  # the source has no land mask: trust the layers below on land
        dropped = np.isfinite(new) & (merged > land_m)
        new[dropped] = np.nan
        state["report"].append(f"{layer['label']}: {dropped.sum():,} cells dropped where the layers below are land (> {land_m:g} m)")
    valid = np.isfinite(new)
    overlap = valid & (new < 0) & (merged < 0)
    s = PLOT_STEP
    state["diffs"][layer["name"]] = np.where(overlap, new - merged, np.nan)[::s, ::s]
    d = (new - merged)[overlap]
    p50 = np.median(d) if d.size else np.nan
    corr, seam_d = seam_correction(new, merged, valid, grid)
    after = np.where(valid, new, merged + corr)
    state["report"] += [
        f"{layer['label']}: {valid.sum():,} cells with data",
        f"  overlap with layers below (both wet, {d.size:,} cells): median new - below {p50:+.1f} m",
        mismatch_line(layer["label"], seam_d),
        seam_check(new, merged, after, valid, grid),
    ]
    state["correction"] = np.where(valid, 0.0, state["correction"] + corr).astype(np.float32)
    state["source"][valid] = k
    return after.astype(np.float32)


def stitch(grid: Grid):
    from tides import offset_field  # here, not at the top: tides -> etopo_sources -> stitch

    base = LAYERS[0]
    merged = to_elevation(warp(base, grid), base)
    if np.isnan(merged).any():
        raise SystemExit("ETOPO does not cover the whole grid")
    state = {
        "source": np.zeros(grid.shape, np.int8),
        "correction": np.zeros(grid.shape, np.float32),
        "report": [f"grid {grid.nx} x {grid.ny} (lon x lat), {grid.dx:.1f} x {grid.dy:.1f} m"],
        "diffs": {},
        "msl_minus_mllw": offset_field(grid.shape),
    }
    for k, layer in enumerate(LAYERS[1:], start=1):
        merged = add_layer(k, layer, merged, state, grid)
    return merged, state


def write_netcdf(elev, state, grid: Grid):
    """North-up arrays -> ascending-latitude netCDF with make_grid's 'gebco' names."""
    flags = {
        "flag_values": list(range(len(LAYERS))),
        "flag_meanings": " ".join(layer["name"] for layer in LAYERS),
    }
    ds = xr.Dataset(
        {
            "elevation": (("lat", "lon"), elev[::-1], {"units": "m", "positive": "up"}),
            "source": (("lat", "lon"), state["source"][::-1], flags),
            "seam_correction": (
                ("lat", "lon"),
                state["correction"][::-1],
                {"units": "m", "long_name": "added to the lower source to meet a better one"},
            ),
            "msl_minus_mllw": (
                ("lat", "lon"),
                state["msl_minus_mllw"][::-1],
                {"units": "m", "long_name": "MSL - MLLW from NOAA tide stations (tides.py)"},
            ),
        },
        coords={"lon": grid.lon, "lat": grid.lat[::-1]},
        attrs={
            "title": "Alaska Peninsula stitched bathymetry",
            "sources": "; ".join(layer["label"] for layer in LAYERS),
            "method": "see NOTES.md next to stitch.py",
            "vertical_datum": "mean sea level: ETOPO EGM2008 as is; Zimmermann MLLW depths moved "
            "down by msl_minus_mllw (see NOTES.md)",
        },
    )
    enc = {v: {"zlib": True, "complevel": 4, "chunksizes": (512, 512)} for v in ds.data_vars}
    ds.to_netcdf(OUTPUT, encoding=enc)
    print(f"wrote {OUTPUT}")


def hillshade(elev: np.ndarray, dx: float, dy: float, exaggeration: float = 5.0):
    """Shaded relief, light from the north-west at 45 degrees; land masked."""
    gy, gx = np.gradient(exaggeration * elev, dy, dx)
    slope = np.arctan(np.hypot(gx, gy))
    aspect = np.arctan2(-gx, gy)  # rows run north to south
    az, alt = np.deg2rad(315.0), np.deg2rad(45.0)
    shade = np.sin(alt) * np.cos(slope) + np.cos(alt) * np.sin(slope) * np.cos(az - aspect)
    return np.ma.masked_where(elev >= 0, shade)


def plot_hillshade(path, elev, lon, lat, step, grid: Grid, title):
    import matplotlib.pyplot as plt

    shade = hillshade(elev, grid.dx * step, grid.dy * step)
    fig, ax = plt.subplots(figsize=(11, 8))
    ax.set_facecolor("0.85")
    ax.pcolormesh(lon, lat, shade, cmap="gray", vmin=0, vmax=1, shading="auto")
    ax.set_title(title)
    fig.savefig(path, dpi=150)
    plt.close(fig)


def plot_overview(elev, state, grid: Grid):
    import matplotlib.pyplot as plt
    from matplotlib.colors import ListedColormap

    s = PLOT_STEP
    x, y, e = grid.lon[::s], grid.lat[::s], elev[::s, ::s]

    fig, ax = plt.subplots(figsize=(10, 7))
    im = ax.pcolormesh(x, y, np.ma.masked_greater(e, 0), vmin=-1000, vmax=0, shading="auto")
    ax.contour(x, y, e, levels=[0], colors="k", linewidths=0.4)
    fig.colorbar(im, label="elevation (m), clipped at -1000")
    ax.set_title("Stitched bathymetry")
    fig.savefig(FIGURES / "elevation.png", dpi=130)
    plt.close(fig)

    fig, ax = plt.subplots(figsize=(10, 7))
    cmap = ListedColormap(["0.8", "tab:blue", "tab:orange", "tab:red", "tab:green"][: len(LAYERS)])
    im = ax.pcolormesh(
        x,
        y,
        state["source"][::s, ::s],
        cmap=cmap,
        vmin=-0.5,
        vmax=len(LAYERS) - 0.5,
        shading="auto",
    )
    ax.contour(x, y, e, levels=[0], colors="k", linewidths=0.4)
    cb = fig.colorbar(im, ticks=range(len(LAYERS)))
    cb.ax.set_yticklabels([layer["label"] for layer in LAYERS])
    ax.set_title("Source of each cell")
    fig.savefig(FIGURES / "source.png", dpi=130)
    plt.close(fig)

    panels = list(state["diffs"].items()) + [("seam_correction", state["correction"][::s, ::s])]
    fig, axs = plt.subplots(1, len(panels), figsize=(6 * len(panels), 5), squeeze=False)
    for ax, (name, d) in zip(axs[0], panels):
        im = ax.pcolormesh(x, y, d, cmap="RdBu_r", vmin=-20, vmax=20, shading="auto")
        ax.set_title(f"{name} (m)" if name == "seam_correction" else f"{name} minus below (m)")
        fig.colorbar(im, ax=ax)
    fig.savefig(FIGURES / "differences.png", dpi=110)
    plt.close(fig)


def make_figures(elev, state, grid: Grid):
    import matplotlib

    matplotlib.use("Agg")
    FIGURES.mkdir(exist_ok=True)
    plot_overview(elev, state, grid)
    s = PLOT_STEP // 2
    plot_hillshade(
        FIGURES / "hillshade.png",
        elev[::s, ::s],
        grid.lon[::s],
        grid.lat[::s],
        s,
        grid,
        "Shaded relief (5x vertical), every 8th cell",
    )
    for name, (w, e, south, north) in SEAM_ZOOMS.items():
        cols = (grid.lon >= w) & (grid.lon <= e)
        rows = (grid.lat >= south) & (grid.lat <= north)
        plot_hillshade(
            FIGURES / f"hillshade_{name}.png",
            elev[np.ix_(rows, cols)],
            grid.lon[cols],
            grid.lat[rows],
            1,
            grid,
            f"Shaded relief (5x vertical), full resolution: {name}",
        )
    print(f"figures in {FIGURES}")


def main() -> None:
    grid = Grid()
    print(f"target grid {grid.nx} x {grid.ny} (lon x lat)")
    elev, state = stitch(grid)
    write_netcdf(elev, state, grid)
    report = "\n".join(state["report"]) + "\n"
    (HERE / "report.txt").write_text(report)
    print(report)
    make_figures(elev, state, grid)


if __name__ == "__main__":
    main()
