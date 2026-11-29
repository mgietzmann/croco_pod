---
name: machines
description: Which machines run the sims - M1 MacBook Air (until 2026-11-28) and the dedicated Ubuntu x86_64 PC (from 2026-11-28); what differs between them
metadata:
  node_type: memory
  type: project
  originSessionId: f999ec90-8071-4f02-95af-26c4d316bc4e
  modified: 2026-11-28T23:42:54.960Z
---

- **M1 MacBook Air** (until 2026-11-28): 16 GB, 4P+4E cores, Docker Desktop (~10 GB visible), arm64. All timings in
  [[amchitka-run-cost]], building_intuition/Context.md and Notes.md were measured here. Disk got tight (25 GB free).
- **Ubuntu PC** (from 2026-11-28): 32 GB RAM, 6 cores at 3.6 GHz, 1 TB disk, used only for sims. x86_64 (assumed from
  "old PC"; check `uname -m`). Repo moved by git push/clone; outputs (.nc) did not come along.

Differences to keep in mind on the PC:
- The Dockerfile picks micromamba for x86_64 already; the conda solve of toolchain.yml may give different builds. Check
  `gfortran --version`, `mpirun --version`, `nc-config --version` against CLAUDE.md (GCC 15.3, OpenMPI 5.0, NetCDF-F 4.6).
- `-mcmodel=medium` is only stripped on aarch64 by croco-new-config; sim folders copied from the Mac have it stripped
  already. Fine for grids under 2 GB static per rank; bigger grids on x86_64 need it back.
- Results will not be bit-identical to the Mac runs (different CPU/compiler build). Breaking runs diverge in detail.
  Compare statistics, not bits; rerun a smoke test before trusting a comparison.
- All timings must be re-measured (6 cores, no Docker Desktop limit; oversubscription setting not needed). The sill
  runs use 4 ranks via param.h default NP_XI=4; 6 ranks needs a recompile.

**How to apply:** first session on the PC: verify toolchain, run CLAUDE.md smoke test, time the sill 200-step smoke on
4 and 6 ranks before proposing long runs. Ask before running ([[ask-before-running]]).
