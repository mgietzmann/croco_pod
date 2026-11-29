---
name: croco
description: Working with CROCO in this workspace (croco_pod) - setting up, running, checking and plotting configs, tutorials and sims. Use for any CROCO model task here.
---

# CROCO in croco_pod

## The toolbox: alligator

Reusable code for CROCO work lives in the `alligator` Python package at the repo root, not in per-folder scripts:
getting data, building inputs (grid, initial, boundary, forcing), checking runs, plotting and movies.

- Use croco_pytools (`$PYTOOLS_DIR`) where it covers the job; alligator fills the gaps around it and does not
  re-implement it.
- Before writing a script, look in `alligator/` and its `croco-*` commands (`[project.scripts]` in `pyproject.toml`)
  for one that already does it.
- alligator is installed editable into `/opt/venv`, so `import alligator` works anywhere in the container; CLI
  commands are `croco-<tool>`, on PATH.
- A one-off script stays in its run folder. When the same job is needed a second time, propose it for alligator
  ("Tool candidate: ...") instead of copying it.
- New or changed alligator code starts as a spec in `alligator/design/` (process in `alligator/design/README.md`).
  Code is written only after the user approves the spec.
- Scripts already in `sims/` and `building_intuition/` stay where they are: they reproduce past runs.

## Seeding a config

Use `croco-seed DEST --croco-in SUFFIX`, not `create_config.bash`. `jobcomp` copies all source from `$CROCO_SRC`
into `Compile/` and then overlays local `*.F`/`*.h`, so a config needs only `cppdefs.h`, `param.h`, `jobcomp`,
`croco.in`. Keep any other local copy out: it silently overrides the source.

## Before a run

Agree with the user on what gets measured (which numbers, where, at what times) and which figures or movie,
and write that in the folder's NOTES.md. Run only once that is agreed. Afterwards, report each agreed item
first; anything else found comes after, labelled as extra.

## Building a custom model

Build it up one input at a time, from what should matter most to what should matter least, so each step
can be debugged and its effect seen:

- Start from the grid and bathymetry at rest (nothing should move), then add forcing one piece at a time,
  e.g. tide, boundary currents, rivers and T/S (density), atmosphere (wind, heat, pressure), waves, sediment.
- The order depends on the place and the question: propose an order with the reason for it, and let the
  user choose.
- All steps live as subfolders of one folder for the model being built (e.g. `sims/<model>/<nn>_<step>/`).
  Each step is its own run, with outputs agreed before it runs (see "Before a run") and compared against
  the previous step.

## Talking with the user

- Run the simulations and report what was agreed. Don't guess what the user is trying to work out, and
  don't add interpretation they didn't ask for.
- Keep replies to a couple of short paragraphs: what ran, where the figures are, the agreed numbers.
  Offer at most one next step. Questions get short answers so it stays a conversation.

## Lessons learned

Each entry: what we ran, what went wrong, why, how we ended up running it.

### Halving dx needs more than halving dt near a river mouth

- Ran: RIVER with 2-cell (1 km) channels at dx = dy = 500 m (was 1 km), dt 270 s (was 540), NDTFAST 60.
- Went wrong: blew up on day 0.33 (step ~105) at the channel mouth, `STEP2D: ... BLOW UP`, VMAX > 100 m/s.
  The barotropic Courant number (Cu_max in run.log) was unchanged at 0.48 and u dt/dx was ~0.3 in both
  runs, but the vertical Courant number w dt/Hz in the thin surface layers at the mouth was 1.82 (0.75 in
  the 1 km run). The east edge of the box was not the cause (same blow-up with it restored).
- Why: a Courant number above 1 means the water moves more than one cell per time step. The scheme only
  passes information to the neighbouring cell each step, so it can't keep up and errors grow. The outflow
  at the mouth pushes water up through surface layers ~1 m thick, so the vertical number went over 1 first.
- Ran it with: dt 135 s (NTIMES and NWRT doubled); 5 days, `MAIN: DONE`, max w dt/Hz 0.80 in the
  6-hourly history.

### Put river sources at the head of a channel, not on the bare coast

- Ran: RIVER with PSOURCE in long channels (stock), in 2-cell channels, and directly on the coast.
- Went wrong: on the bare coast the plume came out weaker and thicker.
- Why: with the same inflow profile in all three runs, the coast run was still weaker, so it is the channel.
- Ran it with: a short channel (2 cells) carved into the land; it did as well as the long stock channels.

### With USE_CALENDAR, the dates and output_time_steps in croco.in override NTIMES and NWRT

- Ran: ESTUARY as stock, expecting NTIMES 8640 (12 h) and history every NWRT = 100 steps.
- Went wrong: it ran 24 h with hourly history. run.log said "Ntimes from date_start and date_end: 17280".
- Why: with USE_CALENDAR, the run length comes from start_date / end_date, and the history interval from
  output_time_steps DT_HIS (hours): read_inp.F sets nwrt = ceiling(dt_his*3600/dt). NTIMES and NWRT in
  croco.in are ignored.
- Ran it with: set run length and output interval through start_date / end_date and output_time_steps,
  and check the "Ntimes from date_start" line in run.log.

## How this skill grows

Entries are added only with the user's approval of the exact wording. Each must be reusable beyond one case,
earned (cost time, docs wrong or silent, or specific to this container) and verified by a run; workflow entries
must have worked at least twice. Per-run facts go in that folder's NOTES.md instead.
