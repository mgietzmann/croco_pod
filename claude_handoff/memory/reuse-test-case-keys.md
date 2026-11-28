---
name: reuse-test-case-keys
description: "Each simulation lives in its own folder; adapt the closest existing CROCO case key in place, don't invent new case keys"
metadata:
  node_type: memory
  type: feedback
  originSessionId: c4396350-4276-4154-aafa-12300d8e82db
  modified: 2026-11-23T15:23:22.940Z
---

When setting up a simulation, reuse the closest existing CROCO case key (e.g. `INTERNAL` + `INTERNALSHELF` for the Amchitka lee-wave run) and edit that key's blocks in the folder's own `param.h` / `cppdefs.h`. Do not add a new case key (e.g. `AMCHITKA`) or build a parallel configuration.

**Why:** User keeps each simulation in a separate folder (e.g. `sims/amchitka/`), so the per-folder copies of `param.h`/`cppdefs.h` are already isolated; a new key is needless duplication. User interrupted me when I introduced `AMCHITKA` (2026-11-23).

**Caveat (2026-11-23):** before picking a key, grep what it touches in the source. `INTERNAL` turned out to hard-wire an M2 body force into step2d.F/step3d_fast.F, so Amchitka moved to `REGIONAL`, which only appears in analytic routines.

**How to apply:** Change the existing case's parameter lines (comment out upstream values for reference, document the reasoning inline). Per-folder defaults like the MPI split can go in the `#else` branch. Related: [[realistic-sim-tracking-plan]].
