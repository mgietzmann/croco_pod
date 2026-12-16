# peninsula_2km_sep: plan for a September 2020 model around Chignik

User, 2026-12-13: "September 2020 for the following box: Lon 165.1°W to 151.8°W, Lat 53.0°N to 58.5°N.
We've got a whole bunch of tags in Chignik at this time and I'm mighty curious about the ocean dynamics there."

**Approved (user, 2026-12-13, "Go for it"):** west edge 166.0W, all downloads below, folder name `sims/peninsula_2km_sep`.
Progress is in NOTES.md.

This is a new domain, not another month of the gulf model. The gulf box was 156-144W, 54-61.7N, so most of the new box is outside every
data set we have on disk. The plan reuses the gulf stack's steps (00 grid → 01 tides → 02 initial and boundary → 03 atmosphere →
04 rivers → month run), with the same physics and keys as gulf_2km v2: the freezing-point SEA_ICE_NOFLUX, and hourly 3D u, v on.

## The box

- **Size.** 165.1-151.8W is 13.3° of longitude, about 830 km at 56N; 53.0-58.5N is about 610 km. At the gulf's 2 km spacing
  (dlon 0.0345, dlat 0.018) that is about 386 × 306 cells, about 118k. That is a bit less than gulf_2km (350 × 430 = 150k), so
  runs should take about the same as gulf (roughly 16-20 h a month on 12 ranks, with hourly 3D currents).
- **What it contains.** The Alaska Peninsula with Chignik (56.3N 158.4W) in the middle, and the Shumagin Islands. It reaches the
  Pacific shelf and slope to the Aleutian Trench in the south. In the north it covers southern Bristol Bay and the Bering shelf to
  58.5N (Ugashik and Egegik; Naknek and Kvichak are just north of the edge). It includes all of Kodiak Island (its east coast is at
  about 152.2W), and the lower half of Shelikof Strait.
- **Open boundaries.** All four sides are open (west, north, east and south), unlike the gulf grid.
- **Points to decide:**
  1. **West edge and Unimak Pass.** Unimak Pass (about 164.8W, 54.4N) is the main Pacific-Bering exchange in the box, and 165.1W
     puts it about 1 cell from the boundary, where the sponge layer would damp it. **Recommendation: move the west edge to 166.0W**
     (adds about 30 km), so the pass is inside the model with the sponge clear of it. Alternatively, keep 165.1W and accept a
     boundary-driven pass.
  2. **East edge.** 151.8W crosses the shelf just east of Kodiak, in the Alaska Coastal Current. GLORYS sets the ACC there. That
     seems fine; no change is recommended.
  3. **North edge.** 58.5N crosses Bristol Bay. The boundary there comes from GLORYS, which is coarse (1/12°) on that shallow
     shelf. Fine for Chignik, which is far away.

## Data: what we have and what has to be downloaded

| Input | Have | Needed for September 2020 in this box |
|---|---|---|
| Bathymetry | WGOA 100 m grid (160-152W, 53-59N) in `data/bathymetry/gulf_of_alaska/raw/wgoa/`: covers Chignik, Shumagins, Kodiak | West of 160W and the Bering side: ETOPO 2022 tiles (NCEI). Possibly also an AFSC Aleutian / Bering grid if one covers 166-160W (to be checked: a web search, then a download only after your OK). New stitch → `data/bathymetry/alaska_peninsula/` |
| Tides | Global FES2022b and FES2014a in `.cache/aviso/` | Nothing to download; crop to the new grid with `croco-aviso-tides` |
| Ocean (initial, boundary) | Gulf box only | GLORYS12 daily, 2020-08-31 → 10-02, new box + 1° margin (Copernicus Marine, login already set up). About 2-3 GB, estimated |
| Atmosphere | HRRR-AK cache for 2022 only (25 GB) | HRRR-AK September 2020 from the NOAA AWS archive, whole domain, about 8 MB an hour → about 6 GB. **Risk:** in 2020 HRRR-AK was version 3; `croco-hrrr-ak` was only tested on 2022 (v4) files. The plan is to check one file first |
| Rivers | GloFAS in the gulf box only | GloFAS v4 Aug-Oct 2020 for the new box (EWDS, login set up). USGS daily gauges in the box for 2020: probably few or none (to be checked). Without them, flows come from GloFAS only, and temperatures need a choice (see below) |

All downloads go to new `data/*/alaska_peninsula/` folders. Nothing in the gulf folders changes.

## Steps

1. **Bathymetry** (after you approve the sources): fetch, stitch and check figures, then show you the Chignik and Unimak details.
2. **00 grid:** `build_grid.py` and `grid.ini` from gulf_2km with the new box. The main water body point moves to the shelf (about
   157W, 55.5N). Bristol Bay stays connected through the Bering side. The plan is to check Chignik Lagoon and Bay, the Shumagins
   and Unimak Pass in figures.
3. **01 tides, 02 initial and boundary, 03 atmosphere:** as gulf, with 2020 dates. Then a 3-day test run without rivers (03a),
   which also gives the wet reference for river carving.
4. **04 rivers:** croco-rivers with GloFAS. The new `rivers.toml` needs choices on gauges and temperatures. No sea ice in September,
   but the patch stays in for consistency.
5. **The month:** Sep 1 → Sep 30 23:00, hourly 3D u, v, with daily restarts. Month checks as March, November and April.

Rough time: about a day of downloads and setup (HRRR is the slow part), then about a day of compute.

## Questions for you

1. West edge: 166.0W (recommended) or 165.1W?
2. Downloads, all to new folders:
   - ETOPO tiles;
   - a web search for AFSC Aleutian/Bering bathymetry, and its download if one fits;
   - GLORYS September 2020;
   - HRRR-AK September 2020;
   - GloFAS Aug-Oct 2020;
   - USGS gauge lookup.

   OK to go?
3. Name: `sims/peninsula_2km_sep` (this folder), or something else?
