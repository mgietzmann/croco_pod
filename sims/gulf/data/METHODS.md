# Gulf bathymetry: methods

One bathymetry grid for the gulf model box, 156–144W, 54.0–61.7N: the shelf including Cook Inlet, the
slope, and abyssal plain all along the south edge.
It is made from three high-resolution NOAA compilations, with gaps filled from a global grid.

```sh
python fetch.py    # download + unpack into raw/ (rerun-safe, checksums verified)
python stitch.py   # -> gulf_bathy.nc, figures/, stitch_report.txt
```

Needs `rasterio`, which brings GDAL to read the ESRI grids. All settings (box, grid, seam widths,
priorities, URLs) are in `sources.py`.

## Sources

| Layer (priority, high → low) | Cell | Covers | From |
|---|---|---|---|
| ETOPO cells built from GMRT v4.0 multibeam (ETOPO source ID 5) | 15″ | multibeam swaths, mostly slope and deep water (34 % of ETOPO's wet cells in the box) | ETOPO tiles + their source-ID tiles (`raw/etopo_sid/`); rule: measured beats interpolated |
| Cook Inlet (Zimmermann & Prescott 2014, NOAA TM AFSC-275) | 50 m | 154.3–148.9W, 58.8–61.6N, incl. Knik/Turnagain Arms | [InPort 22166](https://www.fisheries.noaa.gov/inport/item/22166); file via Wayback (AFSC link is dead) |
| Western GOA (Zimmermann et al. 2019, Geosciences 9:409) | 100 m | 160–152W, 53–59N (Shelikof, Kodiak) | [journal supplement](https://www.mdpi.com/2076-3263/9/10/409/s1), `WGOA_bathy_geotiff.zip` inside it |
| Central GOA (Zimmermann & Prescott 2015, NOAA TM AFSC-287) | 100 m | 154.6–134.2W, 53.9–60.7N | [InPort 22897](https://www.fisheries.noaa.gov/inport/item/22897); file via Wayback |
| ETOPO 2022 v1, surface, 15″ (NCEI) | ≈240 × 460 m | global; fills the rest (north Prince William Sound above 60.7N, land) | [NCEI](https://www.ngdc.noaa.gov/mgg/global/relief/ETOPO2022/), 4 tiles |

All three Zimmermann grids come from NOS hydrographic soundings (lead-line and single-beam, 1901–1999), plus
newer multibeam data for WGOA. They are depth positive down, clipped at the shoreline, and in Alaska Albers
(NAD83; same parameters as EPSG:3338, read from the files' `prj.adf`). AFSC calls the Cook Inlet and CGOA
grids "first drafts". None of them may be used for navigation.

ETOPO was picked over GEBCO because NCEI serves it as tiles a script can download. GEBCO only comes as a
4 GB global zip or from an interactive web app.

## On disk (not in git)

| | Size |
|---|---|
| `raw/cook/` | 38.5 MB zip + 99 MB ESRI grid |
| `raw/cgoa/` | 165.5 MB zip + 290 MB ESRI grid |
| `raw/wgoa/` | 200.8 MB zip (whole supplement) + 69.5 MB inner zip + GeoTIFF (~200 MB, est.) |
| `raw/etopo/` | 4 GeoTIFF tiles, ~86 MB |
| `raw/manifest.json` | size + SHA-256 of every download, checked on rerun |
| `gulf_bathy.nc` | 289 M cells, 983 MB compressed |

## Stitching (`stitch.py`)

1. **Common grid.** Regular lon/lat (WGS84), 1.5″ in latitude × 3″ in longitude (46.3 × 48.4 m at
   58.5N), so the 50 m Cook Inlet data keeps its detail. It covers the model box plus 0.2° on each side
   (156.2–143.8W, 53.8–61.9N): 14880 × 19440 cells. (Runs 1–3 used 156.5–143.5W, 55–62N.) The NAD83 vs WGS84 difference (~1–2 m) is ignored.
2. **Warp** every source onto it **bilinearly**. The grid is as fine as or finer than every source, so
   nothing is averaged away. The model grid is coarsened from this later by `make_grid.py`, which does a
   cosine-weighted average over each model cell (`WEIGHTED_AVERAGING` in `compute_hraw.F`).
3. **Sign and land:** convert depths to elevation (positive up, ocean negative). The script stops if a
   source's median isn't positive depth. The CGOA and Cook Inlet grids store land as −0.0, not nodata
   (19.6 M and 14.5 M cells), so values with |z| < 1e-6 are dropped there (`zero_is_land`). Real
   intertidal values (down to −17 m) are clearly non-zero and are kept.
4. **Layering:** start from ETOPO everywhere, then lay CGOA, WGOA, Cook Inlet and the GMRT-sourced ETOPO
   cells on top, in that order.
   **A better source is never changed**: inside its coverage its values are used as they are.
5. **Seams: bend the lower layer to meet the better one.**
   - Mismatch `D = better − lower` on the better source's edge cells (both wet), at open-water edges and
     at shorelines alike.
   - Every cell outside the better source takes `D` from its nearest edge cell. That's a straight line, so
     it can reach across a narrow strip of land.
   - Split `D` into a smooth part (Gaussian, 2 km) and the small-scale rest. Add the smooth part to the
     lower layer, fading out over 15 km. Add the rest, fading out over 1 km. Both fades are cosine-shaped,
     so they put no kink in the slope.
   - Result: no step at the seam, and no added roughness. The cost is a gentle extra slope of about
     `D·π/(2·15 km)` in the lower layer (0.26 % for a 25 m mismatch). Land is never changed.
   - Tested on a synthetic case (25 m offset + 3 m noise): step 25.1 m → 0.0 m. Not yet tested on the real
     data.
6. **Output** `gulf_bathy.nc`:
   - `lon`, `lat`, `elevation` (m, up). Names match the `"gebco"` reader in
     `$PYTOOLS_DIR/prepro/readers.jsonc`, so `make_grid.py` reads it directly.
   - `source`: which layer each cell came from.
   - `seam_correction`: how much the lower layer was bent (m).
   - No smoothing here: `make_grid.py` smooths for the model grid.
7. **Checks** (`stitch_report.txt`, `figures/`):
   - Mismatch at each seam (median, 5–95 %) and over the whole overlap.
   - **Seam slope check:** slope median and p99 within 500 m of each open-water seam, for a naive overlay
     and for the bent result, next to the same numbers 3–10 km inside and outside the seam. Pass = the bent
     seam is no steeper than its surroundings.
   - `hillshade.png` (whole box), plus full-resolution `hillshade_<zoom>.png` at the lower Cook Inlet,
     Prince William Sound and Kodiak/Shelikof seams. Shaded relief makes any seam stand out.
   - `elevation.png`, `source.png`, `differences.png` (each source minus what lies beneath it, plus
     `seam_correction`).

## Open items

- **Vertical datum: Zimmermann grids are MLLW, not corrected yet.**
  - Cook Inlet: MLLW, stated. Zero depth is MLLW (AFSC-275 p. 21), and cross-sections are drawn "from
    the MLLW sea surface" (p. 18). The shoreline is MHW, entered as negative depth from each survey's tide
    data: −9.2 m Turnagain Arm, −9.1 m Knik Arm, ~−7 m Fire Island, −5.5 to −6.9 m mid-inlet, −4.4 to
    −5.4 m Kachemak Bay, −3.4 m Halibut Cove Lagoon (p. 17).
  - WGOA: MLLW, stated ("referenced to the vertical datum of MLLW", Zimmermann et al. 2019, p. 9).
  - CGOA: not stated. Same authors and method; soundings "tidally corrected" with a MHW shoreline
    (AFSC-287 pp. 16, 25). MLLW by NOS convention: very likely, not proven.
  - ETOPO: EGM2008, "for most purposes an adequate approximation of mean sea level" (User Guide p. 3).
  - **Done (run 3, 2026-11-30): Zimmermann layers moved to MSL** with `tides.py`. MSL − MLLW at the
    81 NOAA CO-OPS stations in the box that have both datums (Eklutna, Knik River, Takli Island lack
    MSL) runs from 1.32 m (Kodiak outer coast) through ~2.0 (PWS) to 5.39 m (Goose Creek, upper Knik
    Arm). Spread with inverse-distance² weighting, distance measured through water on a ~1 km grid,
    so it doesn't reach across the Kenai Peninsula or Kodiak. No stations offshore: there the value
    is an average of distant stations (~2 m), unmeasured. Saved as `msl_minus_mllw` in
    `gulf_bathy.nc`; map in `figures/msl_minus_mllw.png`.
  - Check: near Anchorage the highest Cook Inlet cells (the MHW shoreline) now sit at +4.05 m; NOAA
    Anchorage MHW − MSL is 3.65 m. Before the correction they were ~+9 m above the zero level.
  - Zimmermann minus ETOPO over the overlap went from about −0.5 m to −2.0 (WGOA), −2.4 (CGOA) and
    −3.1 m (Cook Inlet). So nearshore ETOPO (mostly GEBCO there) looks MLLW-based too, even though
    ETOPO says EGM2008. That's inferred, not proven. Where ETOPO is used alone near the coast (north
    PWS fjords, coastal slivers), it is probably ~2 m too shallow; seam bending pulls it to the
    corrected Zimmermann values within 15 km of their edges.
  - Also noted in AFSC-287 (p. 58): soundings from before and after the 1964 earthquake mix where the
    land moved vertically (they cleaned this up at Middleton Island).
- Source quality, seen in the hillshades of the first run (2026-11-30):
  - Zimmermann grids on the continental slope and trench show smooth interpolation blobs where soundings
    are sparse, e.g. near 57N 150.7W and 55.5N 154W.
  - CGOA has blocky patches, e.g. near 59.1N 151.2W and 57.4N 151.7W.
  - ETOPO in north Prince William Sound has flat-floored fjords, e.g. −422 m flat over ~5 km at 148.25W.
- ETOPO source IDs (`python etopo_sources.py` → `figures/etopo_sources.png`, `etopo_sources.txt`; ID
  table from the ETOPO 2022 User Guide v1.2, pp. 6–7). Share of ETOPO's wet cells by source: whole box
  GEBCO 53.9 %, GMRT multibeam 33.8 %, NOAA Regional DEMs 11.7 %, CUDEM 0.6 %. Inside CGOA: GEBCO 42.1,
  GMRT 37.0, Regional DEMs 20.8. Inside WGOA: GEBCO 76.5, GMRT 23.2. Inside Cook Inlet: GEBCO 82.1,
  CUDEM 12.1, Regional DEMs 5.8.
- With GMRT on top (run 2, 2026-11-30): the big smooth blobs on the slope are gone where swaths exist.
  GMRT seam check: p99 slope 40.2 % at the seam (60.9 % with a plain overlay) vs 45.0 % inside the swaths
  and 25.1 % outside. Between swaths, where no source has measurements, the Zimmermann triangulation still
  shows facets and rings 5–10 km across (e.g. 56.8–57.4N 151.5–150W, 55.3–55.9N 155–154W).
  **Accepted for now (2026-11-30):** it's on the slope, not the shelf. The way to fix it properly would be
  a sounding-density map from the NCEI NOS surveys, to know where Zimmermann actually had data. Run 1 figures
  are kept in `figures/v1_no_gmrt/`.
- Measured: `fetch.py` 4 min 52 s (Wayback SHA-1s matched). `stitch.py` run 1: 4 min 35 s, 19.1 GB peak
  RAM; run 2 (with GMRT): 6 min, 21.2 GB; run 4 (new box 156–144W, 54.0–61.7N, MSL correction):
  7 min 5 s, 23.1 GB.
