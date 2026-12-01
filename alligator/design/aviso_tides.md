# aviso_tides

**Status:** drafted

## Table of Contents

- [aviso_tides](#aviso_tides)
  - [Table of Contents](#table-of-contents)
  - [Purpose](#purpose)
  - [Scope](#scope)
  - [Background](#background)
  - [Decisions](#decisions)
  - [Design](#design)
    - [Secrets file](#secrets-file)
    - [Interface](#interface)
    - [Sources](#sources)
    - [Behaviour](#behaviour)
    - [Cache](#cache)
    - [Output](#output)
    - [Tests](#tests)

## Purpose

Download FES tidal harmonics (heights and depth-averaged currents) from AVISO+ for a list of tidal
constituents ("waves"), crop them to a model's box, and write them where croco_pytools' `make_tides.py`
reads them. One command replaces a manual login, a ~6 GB download and hand extraction, and survives
container rebuilds.

## Scope

Covers the AVISO+ login (from a workspace secrets file), the encrypted download, checksums, a reusable
cache of the global files, extracting the wanted waves, cropping to a lon/lat box, and printing the
`[Tide_Input_Files]` block for `tides.ini`.

Does not cover:
- building the CROCO tide forcing file: croco_pytools `make_tides.py`, run on the output;
- creating an AVISO+ account or subscribing to FES: done by the user on the AVISO+ website;
- other tide atlases (TPXO, FES2014 heights): each gets its own doc if needed.

## Background

What AVISO+ serves under `/auxiliary/tide_model/` (listed 2026-12-01):

| Remote path | Content | Size |
|---|---|---|
| `fes2022b/ocean_tide_extrapolated/<wave>_fes2022.nc.xz` | FES2022b heights, 1/30°, 34 waves, one file per wave, values extended onto land | ~160 MB per wave |
| `fes2022b/ocean_tide_20241025/<wave>_fes2022.nc.xz` | FES2022b heights, later release, not extended onto land | ~150 MB per wave |
| `fes2014a_currents/{eastward,northward}_velocity.tar.xz` (+ `.sha256sum`) | FES2014a currents, 1/16°, all 34 waves in one tarball per component, members named `<wave>.nc` (readme) | 2.2 GB each |

FES is a barotropic (single-layer) model. Its heights and currents are tide only: an amplitude and
phase per wave, which average to zero, with no mean or subtidal flow. The currents are averaged over
the whole water column, as FES's own bathymetry sees it, and are what CROCO's open boundaries use as
`ubar`/`vbar`. Gyres and other subtidal flow come from the boundary and initial files (e.g. GLORYS via
pytools `make_bry.py`), not from this tool.

FES2022b has no currents, so currents come from FES2014a. croco_pytools' `fes2022` reader
(`$PYTOOLS_DIR/prepro/readers.jsonc`) is written for that pairing. Its heights variables are
`amplitude`/`phase` and its currents variables `Ua`/`Ug`, `Va`/`Vg`, in separate files per wave.

Access: plain FTP (port 21) sends the password unencrypted, and FTPS is refused. SFTP on port 2221 works
with the same login.

## Decisions

- Chose FES2022b heights + FES2014a currents over heights only or TPXO10 because the user picked it
  (2026-12-01). Open-boundary forcing then includes barotropic velocity, as pytools expects.
- Chose `ocean_tide_extrapolated` over `ocean_tide_20241025` because values over land keep the model's
  coastal cells from interpolating into gaps.
- Chose SFTP over FTP because FTP sends the password in clear text and AVISO refuses FTPS.
- Chose curl over Python `ftplib`/paramiko because curl does SFTP (built with libssh), resumes, and
  needs no new dependency.
- Chose a pinned host-key SHA-256 (`--hostpubsha256`) over `~/.ssh/known_hosts` because `$HOME` is
  rebuilt with the image, and over skipping the check (`-k`) because then a fake server could collect
  the password.
- Chose a netrc file in a private temporary directory (mode 0600, deleted afterwards) over `-u user:pass`
  because command lines are visible to every process (`ps`).
- Chose refusing to run when git does not ignore the secrets file because a committed password cannot be
  taken back (same as [copernicus_login](copernicus_login.md)).
- Chose a shared, git-ignored cache of the global downloads over per-model copies because they are
  model-independent and large (4.4 GB of currents before any wave is used).
- Chose streaming each tarball once and extracting only the wanted members over unpacking all 34 waves
  because the unpacked tarballs would take tens of GB for nothing.
- Chose keeping the source variables, attributes, units and longitude convention (0–360) unchanged over
  converting them because pytools' reader is written for the source format; the tool only crops.
- Chose refusing a box that crosses the source's longitude seam (0°/360°) over stitching because no
  model here crosses Greenwich.
- Chose taking the box from a CROCO grid file (`--grid`) as well as numbers (`--box`) because the grid is
  the source of truth for the model's extent.

## Design

### Secrets file

`<workspace>/.secrets/aviso.env`, created by the user (`.secrets/` is already git-ignored):

```sh
AVISO_USERNAME=...
AVISO_PASSWORD=...
```

### Interface

```python
alligator.aviso_tides.fetch(
    out, waves=DEFAULT_WAVES, *, grid=None, box=None, margin=1.0, secrets=None, cache=None,
) -> dict[str, dict[str, Path]]   # {"M2": {"h": Path, "u": Path, "v": Path}, ...}
```

| Argument | Meaning |
|---|---|
| `out` | folder for the cropped files (see [Output](#output)) |
| `waves` | wave names, any case; `DEFAULT_WAVES` = M2 S2 N2 K2 K1 O1 P1 Q1 |
| `grid` | CROCO grid file; box = min/max of `lon_rho`, `lat_rho` |
| `box` | `(west, east, south, north)` in degrees, either longitude convention; exactly one of `grid` / `box` |
| `margin` | degrees added on every side, so interpolation at the open boundaries has data around it |
| `secrets` | `None` = `<workspace>/.secrets/aviso.env` |
| `cache` | `None` = `<workspace>/.cache/aviso` |

CLI: `croco-aviso-tides OUT (--grid FILE | --box W E S N) [--waves M2,S2,...] [--margin DEG]
[--secrets FILE] [--cache DIR]` (`alligator/cli/aviso_tides.py`). Exit 0 = done, 1 = error. On success
it prints the `[Tide_Input_Files]` block (see [Output](#output)).

### Sources

Host `ftp-access.aviso.altimetry.fr`, SFTP port 2221, root `/auxiliary/tide_model/`.

| Kind | Remote file | Checked with |
|---|---|---|
| `h` | `fes2022b/ocean_tide_extrapolated/<wave>_fes2022.nc.xz` | size from the remote listing |
| `u` | member `<wave>.nc` of `fes2014a_currents/eastward_velocity.tar.xz` | the `.sha256sum` next to it |
| `v` | member `<wave>.nc` of `fes2014a_currents/northward_velocity.tar.xz` | the `.sha256sum` next to it |

The host-key SHA-256 is a constant in the module. It is captured once with `ssh-keyscan` while the module
is implemented and shown to the user before it is committed. A run whose host key does not match fails
before sending the password.

### Behaviour

1. Check the arguments: unknown wave (not one of the 34), both or neither of `grid`/`box`, box crossing
   0°/360°. Fail before touching the network.
2. Check the secrets file: present, both keys non-empty, ignored by git (`git check-ignore`).
3. For each remote file needed and not already valid in the cache: download it with curl over SFTP
   (pinned host key, temporary netrc) to `<name>.part`, check size or SHA-256, then rename. Every
   download, or none, is complete before step 4.
4. Heights: decompress each `<wave>_fes2022.nc.xz` (Python `lzma`) to a temporary file and crop it.
   Currents: stream each tarball once (`tarfile` mode `r|xz`), extracting only the wanted members
   (matched by base name, ignoring case) to temporary files, and crop them.
5. Crop: keep every variable and attribute, and slice only the `lon`/`lat` index ranges that cover the
   box plus margin (box longitudes are converted to the source's 0–360). Write to a temporary folder,
   then move into `out` once every wave is done.
6. Never print or log the username or password. curl's error output is passed on only after the netrc
   path is removed from it.

Fails (and leaves `out` untouched) if a wanted member is missing from a tarball, a checksum is wrong, or
the cropped box has no water point in a file.

### Cache

```
<workspace>/.cache/aviso/          # `.cache/` added to .gitignore
├── manifest.json                  # remote path → size, SHA-256, download date
├── fes2022b/ocean_tide_extrapolated/m2_fes2022.nc.xz
└── fes2014a_currents/eastward_velocity.tar.xz, northward_velocity.tar.xz
```

The cache mirrors the remote paths and holds compressed downloads only. A cached file is reused when
its size and SHA-256 match `manifest.json`. A run for more waves later downloads only the new height
files; the tarballs are already there.

### Output

```
<out>/
├── fes2022b_h/<wave>.nc    # lower-case wave name, cropped
├── fes2014a_u/<wave>.nc
├── fes2014a_v/<wave>.nc
└── SOURCES.md              # remote paths, checksums, box, margin, date, alligator version
```

Printed for `tides.ini` (pytools tries the wave name as given, lower and upper case):

```ini
[Tide_Input_Files]
tide_reader = fes2022
tide_type = Amp_Phase
tide_dir = <out>/
tide_multi_files = True
tide_multi_files_waves_separated = True
tide_multi_files_elev_file = fes2022b_h/<tide_wave>.nc
tide_multi_files_u_file = fes2014a_u/<tide_wave>.nc
tide_multi_files_v_file = fes2014a_v/<tide_wave>.nc
```

### Tests

`alligator/tests/test_aviso_tides.py`, no network: the curl call is replaced by a fake that copies from
small fixture files (a synthetic FES-like `.nc.xz` and `.tar.xz` built in the test). Cases: secrets file
missing or not ignored by git; unknown wave; box crossing 0°; box from a grid file vs numbers, both
conventions; crop keeps variables and attributes; cache reused (fake not called twice); wrong checksum
leaves `out` and the cache's final names untouched; missing tarball member; the password appears in no
output, exception or command-line argument. One `--runslow` test (skipped by default) lists the real
server with the pinned key.
