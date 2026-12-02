# Guide: bathymetry and model grid

Two parts:

- **Part 1, the bathymetry product:** the best data available for a region, at the finest resolution
  the sources have. Built once and used by every model of that region.
- **Part 2, the model grid:** one resolution, made from Part 1, then tested at rest. Repeated for each
  new resolution or box.

Collect the best information in Part 1 and only coarsen in Part 2.

## Part 1: bathymetry product

Lives in `data/bathymetry/<region>/` at the repository root, so any sim can refer to it:

```
data/bathymetry/<region>/
├── NOTES.md          # decisions, sources, how it was built, checks, known flaws (see 1.7)
├── sources.py        # every setting: extent, grid, priorities, seam widths, URLs
├── fetch.py          # download into raw/
├── stitch.py         # raw/ -> bathy.nc, figures/, report.txt
├── <datum>.py        # vertical datum offset to MSL, if a source needs one (1.6); stitch.py uses it
├── raw/              # downloads (git-ignored)
├── bathy.nc          # the product (git-ignored, rebuilt by the scripts)
└── figures/          # spot-check figures (git-ignored, rebuilt)
```

Git tracks only `*.md` and `*.py`: everything else can be rebuilt by the scripts.

### 1.1 Decide the extent (with the user)

- The region the product must cover, plus a margin (~0.2°), generous enough for any box a model of
  this region might use. Later boxes must fit inside it.
- Which water counts: e.g. whether the product needs bays or lakes cut off from the open ocean (they
  can still become land in Part 2).

### 1.2 Find sources and recommend (with the user)

Search for candidates and present them in a table; the user picks.

| Record for each candidate | Why |
|---|---|
| Cell size, and whether it is measured or interpolated | a fine grid made from sparse soundings is not fine data |
| What it is built from (multibeam, single-beam, lead-line, satellite) and survey years | measured and newer beats interpolated and older |
| Coverage | which part of the extent it can fill |
| Sign (depth down or elevation up) | sign errors flip the ocean |
| Vertical datum (MSL, MLLW, ellipsoid, …), with the page in its docs | CROCO's h is depth below mean sea level |
| Projection | everything is warped to one lon/lat grid |
| How land is stored (nodata, or 0 / −0.0) | zeros must not count as water |
| Licence | can we use and keep it |
| A URL a script can download (dead agency links: try the Wayback Machine) | a source only a web app serves can't be rebuilt |

Global grids (ETOPO, GEBCO) fill gaps. ETOPO's source-ID tiles show which of its cells are multibeam
(GMRT), which are interpolated.

### 1.3 Decide which source wins where (with the user)

Rank the chosen sources. Where they overlap, the higher one is used unchanged and the lower one is bent
to meet it (1.5). Rules, in order:

1. Measured beats interpolated: multibeam cells beat any gridded compilation.
2. Denser or newer surveys beat sparser or older ones.
3. Finer beats coarser, only if the finer grid is actually backed by data at that density.
4. A documented datum beats an unknown one.
5. Still a tie: ask the user.

Write the ranking and the reason for each step into NOTES.md.

### 1.4 Download (`fetch.py`)

Scripted, into `raw/`, with a manifest of size + SHA-256 checked on every rerun. Record time and size.

### 1.5 Stitch (`stitch.py`)

1. One regular lon/lat grid **finer than the finest source** (e.g. 1.5″ × 3″ ≈ 46 × 48 m for 50 m
   data), covering the extent. Warp each source onto it **bilinearly**. Nothing is averaged here.
2. Elevation positive up, ocean negative, variables `lon`, `lat`, `elevation`: croco_pytools'
   `"gebco"` reader then reads it as is.
3. Stop if a source's median has the wrong sign.
4. Drop exact zeros in sources that store land as 0. Real intertidal values are non-zero.
5. Move every source to mean sea level (1.6) before layering.
6. Layer from the lowest rank up. Never change a better source inside its coverage.
7. Seams: bend the lower layer to meet the better one. Take the mismatch on the better source's edge,
   carry it outward from the nearest edge cell, and split it into a smooth part (Gaussian, ~2 km,
   faded over ~15 km) and the rest (faded over ~1 km). Use cosine fades. Leave land untouched.
   Test it on a synthetic step first (it should go to ~0).
8. Keep `source` (which layer each cell came from) and `seam_correction` (m) in `bathy.nc`.

### 1.6 Vertical datum to mean sea level

- Find each source's datum in its docs. Sounding compilations are often MLLW (mean lower low water).
  Global grids may claim MSL but match MLLW data near the coast: check the overlap.
- Build MSL − MLLW from tide-station datums (NOAA CO-OPS in the US). Interpolate with distance measured
  through water, so it can't jump across a peninsula.
- Check at a station: the shoreline (often MHW in charts) should sit near that station's MHW − MSL.

### 1.7 Spot-check figures (`figures/`) and report (`report.txt`)

The user looks at these two before Part 2:

| Figure | Look for |
|---|---|
| `source.png`: which source each cell came from | each source where expected |
| `hillshade.png` (shaded relief, whole extent) + full-resolution `hillshade_<zoom>.png` at each seam and each place that matters (narrow channels, flats) | seams, blocky patches, interpolation facets, flat floors: these only show up in shaded relief |

`report.txt`, checked by Claude: mismatch per seam (median, 5–95 %), and the seam slope check: slope
median and p99 within 500 m of each seam vs 3–10 km either side (pass = no steeper than the
surroundings).

### 1.8 NOTES.md

Holds the history of the product: the extent and why; the candidates and which were picked; the ranking
and its reasons; each source's datum, sign and land encoding with doc references; how to rebuild
(commands, time, RAM, disk); checks and their numbers; flaws seen and accepted; open items.

## Part 2: model grid at one resolution

Lives in the sim, e.g. `sims/<model>/00_grid_rest/`. Reads the Part 1 product; writes `croco_grd.nc`.

### 2.1 Decide (with the user)

| Decision | Why |
|---|---|
| Box and orientation, inside the product's extent | open edges should cross simple bathymetry, with deep water along all of them; a rotated box can clip a slope or leave the product |
| Resolution | halving dx costs ~8× (4× cells, 2× steps): start coarse, get it working, then refine |
| Wetting and drying | WET_DRY needs h < 0 for land that floods (hmin negative); otherwise keep hmin > 0 |
| Water cut off from the open boundary | usually becomes land |
| Smoothing limit `rfact` (rx0) and any `hmax` | start with 0.2 and no hmax; both change the physics |
| Vertical grid (levels, θs, θb, hc) | thin shallow layers limit dt through the vertical Courant number |

### 2.2 Build (`build_grid.py`, `grid.ini`)

Use the pieces of `$PYTOOLS_DIR/prepro/make_grid.py`, changed as follows:

- **Cap land (e.g. +20 m) before averaging onto model cells.** Otherwise a channel narrower than a cell
  averages with the mountains around it and becomes land.
- **With hmin < 0, don't use `lsmooth` as is:** it lifts every h < 0 to ~+0.15 m. Smooth h + 10 m,
  then take the 10 m off.
- **No shapefile needed with hmin ≤ 0:** water is everything deeper than hmin. `single_connect` then
  turns disconnected water into land.

### 2.3 Check the grid

Maps of h, mask, rx0, rx1 and h_raw − h (what smoothing removed); zooms where narrow water matters;
layer thicknesses at a few depths. Count wet cells, cells above MSL, cells shallower than 5 m, and
which narrow channels survived at this resolution.

### 2.4 Test at rest

Agree the outputs in NOTES.md first. Compare each run with the one before.

1. **Uniform T/S, at rest, closed box.** Should not move; anything that does is numerical error. Also
   measures s/step.
2. **Horizontally uniform stratified profile, at rest.** Any current is the sigma-coordinate
   pressure-gradient error over steep slopes. Decide with the user whether it is small enough.

Measure: max |u| and |ubar| over time and where, max |Δzeta|, max vertical Courant, s/step; a movie.
If the error matters: smaller `rfact`, other stretching.

## Diagnosing

| Symptom | Look at |
|---|---|
| Narrow water missing from the mask | land cap, then cell size vs channel width |
| Flats never dry, no h < 0 | the smoothing (lsmooth on negative h) |
| Step or ridge along a straight line | seam: hillshade zoom, seam slope check |
| Coast heights metres off | the source's vertical datum |
| Currents at rest grow on the slope | pressure-gradient error: rx0/rx1 there |
| Currents at rest at seamounts with uniform T/S | NONLIN_EOS compressibility × sigma error (suspected, not proven) |

Run gotchas from the rest runs are in SKILL.md lessons and CLAUDE.md (`_FillValue = 0`, aux history
flag order, `NC4PAR`). One more: with `ANA_INITIAL`, NRREC must be 0 or the analytic start is skipped.
