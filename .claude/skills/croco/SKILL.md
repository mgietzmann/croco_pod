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

## Talking with the user

- Run the simulations and report what was agreed. Don't guess what the user is trying to work out, and
  don't add interpretation they didn't ask for.
- Keep replies to a couple of short paragraphs: what ran, where the figures are, the agreed numbers.
  Offer at most one next step. Questions get short answers so it stays a conversation.

## How this skill grows

Entries are added only with the user's approval of the exact wording. Each must be reusable beyond one case,
earned (cost time, docs wrong or silent, or specific to this container) and verified by a run; workflow entries
must have worked at least twice. Per-run facts go in that folder's NOTES.md instead.
