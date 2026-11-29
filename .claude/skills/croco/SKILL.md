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
- Before writing a script, look in `alligator/` and `bin/croco-*` for one that already does it.
- `import alligator` works from anywhere in the container (`PYTHONPATH` in devcontainer.json); CLI wrappers are
  `bin/croco-<tool>`, on PATH.
- A one-off script stays in its run folder. When the same job is needed a second time, propose it for alligator
  ("Tool candidate: ...") instead of copying it.
- New or changed alligator code starts as a spec in `alligator/design/` (process in `alligator/design/README.md`).
  Code is written only after the user approves the spec.
- Scripts already in `sims/` and `building_intuition/` stay where they are: they reproduce past runs.

## How this skill grows

Entries are added only with the user's approval of the exact wording. Each must be reusable beyond one case,
earned (cost time, docs wrong or silent, or specific to this container) and verified by a run; workflow entries
must have worked at least twice. Per-run facts go in that folder's NOTES.md instead.
