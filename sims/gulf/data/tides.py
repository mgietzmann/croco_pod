"""MSL - MLLW over the grid box, from NOAA CO-OPS tide stations, to move the Zimmermann grids
(depths below MLLW) onto mean sea level, which is what CROCO's h is measured from.

Method (details in METHODS.md):
1. MSL - MLLW at every station with both datums (raw/tides/datums/, fetched by fetch.py).
2. A ~1 km water mask from ETOPO (a block counts as water if any of its ETOPO cells is wet, so
   narrow arms stay connected).
3. Distance from each station to every water block along a path through water (8-neighbour
   shortest path), so stations don't reach across land (Kenai Peninsula, Kodiak Island).
4. Inverse-distance-squared weighting of the stations; land blocks take the nearest water value.
5. Bilinear to the full grid.

Usage: python tides.py  -> figures/msl_minus_mllw.png (stitch.py imports offset_field).
"""

import json

import numpy as np
from scipy.ndimage import distance_transform_edt, zoom
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import dijkstra

from etopo_sources import etopo_layer
from sources import FIGURES, GRID_BOX, RAW

BLOCK = (2, 4)  # ETOPO 15" cells per coarse block (lat, lon): 30" x 60", ~0.93 x 0.97 km
IDW_POWER = 2.0
MIN_DIST_KM = 1.0  # distances below this count as 1 km, so a station's own block stays finite
KM_PER_DEG = 111.32


def station_offsets() -> list[dict]:
    """Stations inside GRID_BOX with MSL and MLLW: id, name, lon, lat, offset (MSL - MLLW, m)."""
    meta = {
        s["id"]: s for s in json.loads((RAW / "tides" / "stations.json").read_text())["stations"]
    }
    out = []
    for path in sorted((RAW / "tides" / "datums").glob("*.json")):
        sid = path.stem
        values = {d["name"]: d["value"] for d in json.loads(path.read_text()).get("datums") or []}
        if values.get("MSL") is None or values.get("MLLW") is None:
            continue
        s = meta[sid]
        out.append(
            {
                "id": sid,
                "name": s["name"],
                "lon": float(s["lng"]),
                "lat": float(s["lat"]),
                "offset": values["MSL"] - values["MLLW"],
            }
        )
    return out


def coarse_water():
    """(water mask, lon, lat) on ~1 km blocks covering GRID_BOX, north-up."""
    elev, transform = etopo_layer("etopo", "*_surface.tif")
    by, bx = BLOCK
    ny, nx = elev.shape[0] // by, elev.shape[1] // bx
    blocks = elev[: ny * by, : nx * bx].reshape(ny, by, nx, bx)
    water = (blocks < 0).any(axis=(1, 3))
    lon = transform.c + (np.arange(nx) + 0.5) * transform.a * bx
    lat = transform.f + (np.arange(ny) + 0.5) * transform.e * by
    return water, lon, lat


def water_graph(water, lon, lat):
    """Sparse 8-neighbour graph between water blocks, edge length in km."""
    ny, nx = water.shape
    idx = np.arange(ny * nx).reshape(ny, nx)
    dlat = abs(lat[1] - lat[0]) * KM_PER_DEG
    dlon = abs(lon[1] - lon[0]) * KM_PER_DEG * np.cos(np.deg2rad(lat))[:, None]
    rows, cols, dist = [], [], []
    for di, dj in [(0, 1), (1, 0), (1, 1), (1, -1)]:
        a = (slice(0, ny - di), slice(max(0, -dj), nx - max(0, dj)))
        b = (slice(di, ny), slice(max(0, dj), nx - max(0, -dj)))
        both = water[a] & water[b]
        step_x = dj * np.broadcast_to(dlon, water.shape)[a]
        length = np.hypot(step_x, di * dlat)
        rows.append(idx[a][both])
        cols.append(idx[b][both])
        dist.append(length[both])
    r, c, d = (np.concatenate(v) for v in (rows, cols, dist))
    n = ny * nx
    return coo_matrix((d, (r, c)), shape=(n, n)).tocsr()


def snap_to_water(stations, water, lon, lat) -> np.ndarray:
    """Flat index of the water block nearest to each station."""
    _, (iy, ix) = distance_transform_edt(~water, return_indices=True)
    nodes = []
    for s in stations:
        i = int(np.clip(np.round((lat[0] - s["lat"]) / (lat[0] - lat[1])), 0, len(lat) - 1))
        j = int(np.clip(np.round((s["lon"] - lon[0]) / (lon[1] - lon[0])), 0, len(lon) - 1))
        nodes.append(iy[i, j] * water.shape[1] + ix[i, j])
    return np.array(nodes)


def coarse_offset():
    """(MSL - MLLW on the ~1 km blocks, water mask, lon, lat, stations)."""
    stations = station_offsets()
    water, lon, lat = coarse_water()
    graph = water_graph(water, lon, lat)
    nodes = snap_to_water(stations, water, lon, lat)
    dist = dijkstra(graph, directed=False, indices=nodes)  # (stations, blocks), km
    w = 1.0 / np.maximum(dist, MIN_DIST_KM) ** IDW_POWER  # inf distance -> weight 0
    values = np.array([s["offset"] for s in stations])
    total = w.sum(axis=0)
    field = np.where(
        total > 0, (w * values[:, None]).sum(axis=0) / np.where(total > 0, total, 1), np.nan
    )
    field = field.reshape(water.shape)
    # Land, and water not connected to any station: nearest value that has one.
    _, (iy, ix) = distance_transform_edt(np.isnan(field), return_indices=True)
    return field[iy, ix], water, lon, lat, stations


def offset_field(shape) -> np.ndarray:
    """MSL - MLLW (m) on the full stitched grid (north-up), float32."""
    field, *_ = coarse_offset()
    fy, fx = shape[0] / field.shape[0], shape[1] / field.shape[1]
    if fy != round(fy) or fx != round(fx):
        raise SystemExit(f"grid {shape} is not a whole multiple of the tide blocks {field.shape}")
    return zoom(field, (fy, fx), order=1, grid_mode=True, mode="nearest").astype(np.float32)


def main() -> None:
    import matplotlib

    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    field, water, lon, lat, stations = coarse_offset()
    fig, ax = plt.subplots(figsize=(12, 8))
    im = ax.pcolormesh(lon, lat, np.ma.masked_where(~water, field), cmap="viridis", shading="auto")
    ax.contour(lon, lat, water.astype(float), levels=[0.5], colors="k", linewidths=0.4)
    ax.scatter(
        [s["lon"] for s in stations],
        [s["lat"] for s in stations],
        c=[s["offset"] for s in stations],
        cmap="viridis",
        vmin=im.get_clim()[0],
        vmax=im.get_clim()[1],
        edgecolors="w",
        s=30,
    )
    fig.colorbar(im, label="MSL - MLLW (m)")
    ax.set_xlim(GRID_BOX["west"], GRID_BOX["east"])
    ax.set_ylim(GRID_BOX["south"], GRID_BOX["north"])
    ax.set_title(f"MSL - MLLW from {len(stations)} NOAA stations (dots), through-water IDW")
    FIGURES.mkdir(exist_ok=True)
    fig.savefig(FIGURES / "msl_minus_mllw.png", dpi=140)
    plt.close(fig)
    print(f"field {field.shape}, {np.nanmin(field):.2f} to {np.nanmax(field):.2f} m")
    print(f"wrote {FIGURES / 'msl_minus_mllw.png'}")


if __name__ == "__main__":
    main()
