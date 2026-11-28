# Handoff to Claude on the sim PC

Written 2026-11-28 by Claude on the M1 MacBook Air, for Claude on the new Ubuntu PC (32 GB, 6 cores, 1 TB, sims only).
Read this, then `CLAUDE.md`, then the memory index.

## 1. Install the memory (user does this once)

Claude Code keeps per-project memory outside the repo, at `~/.claude/projects/<workspace path with / -> ->/memory/`.
The copies in `claude_handoff/memory/` are a snapshot of that folder on the Mac.

- In the dev container (workspace at `/workspaces/croco_pod`, user `croco`):

      mkdir -p ~/.claude/projects/-workspaces-croco-pod/memory
      cp /workspaces/croco_pod/claude_handoff/memory/*.md ~/.claude/projects/-workspaces-croco-pod/memory/

- If the workspace path is different, the folder name changes with it (every `/` becomes `-`). Start Claude once in the
  workspace and look under `~/.claude/projects/` for the new folder.

`MEMORY.md` is the index Claude loads each session; the other files are one fact each. Start with
`amchitka-incremental-plan.md` (current state at the top) and `machines.md`.

The memory files are a snapshot. Once installed, the live copies in `~/.claude/...` are the ones that get updated; this
folder is not kept in sync.

## 2. First session on the PC: check before running anything long

Ask the user before each step (see `ask-before-running.md`).

1. `uname -m`, `nproc`, `free -g`, `df -h .`
2. Toolchain matches CLAUDE.md: `gfortran --version` (GCC 15.3), `mpirun --version` (OpenMPI 5.0),
   `nf-config --version` (NetCDF-Fortran 4.6), `python --version` (3.11). The image is rebuilt from the same
   `toolchain.yml`, but a fresh conda solve on x86_64 may pick different builds. Report differences, do not change pins.
3. CLAUDE.md smoke test (BASIN, 4 ranks, `MAIN: DONE`).
4. Rebuild and smoke the sill run: in `sims/sill_k1_day`, `make_inputs.py` (writes grid/ini/bry), `./jobcomp`, then 200
   steps on 4 ranks (and on 6 ranks if the user wants: needs `NP_XI=6` and a recompile). Record wall time per step.
   The Mac's full day run took 2.1 wall s per ocean s on 4 ranks (0.63 s per step including output every 200 steps;
   25.2 h for 144000 steps).
5. Compare with the Mac smoke statistically (max |u|, max |w|, inversions), not bit for bit: different CPU and compiler
   builds give different round-off, and breaking flows amplify it.

Things that differ from the Mac:
- `-mcmodel=medium`: `bin/croco-new-config` strips it only on aarch64, and the sim folders copied from the Mac already
  have it stripped. Fine while static arrays stay under 2 GB per rank; larger grids on x86_64 need it back.
- No Docker Desktop memory cap: the full 32 GB is visible. `PRTE_MCA_rmaps_default_mapping_policy=:oversubscribe`
  (devcontainer.json) is harmless with ranks <= cores.
- CLAUDE.md still says "Apple Silicon (native arm64)". Updating it is the user's call.

## 3. What came over in git and what did not

In git: configs and scripts of `sims/amchitka_incremental`, `sims/sill_k1_night`, `sims/sill_k1_day`, and all of
`building_intuition/` (configs, scripts, Notes.md, Context.md). Each sim folder's `.gitignore` tracks only the config
files, so outputs must be regenerated (make_inputs.py, jobcomp, run).

Not in git (left on the Mac unless the user copies them):
- All NetCDF output and movies, including the 22 GB `sims/sill_k1_day/khinst_his.nc` and its movies.
- `sims/sill_k1_day/run_day.sh` and `make_blowup_movie.py` (ignored by that folder's .gitignore). run_day.sh is:
  `export GFORTRAN_UNBUFFERED_PRECONNECTED=y; (time mpirun -np 4 ./croco croco.in) > croco.log 2>&1`, refusing to start
  if khinst_his.nc exists.
- Untracked folders: `sims/amchitka` (original 10 m setup and prepro scripts), `sims/amchitka_20m`, `sims/kh_inst`,
  `sims/amchitka_inc_*` (the MOVING_START switch lives only in amchitka_inc_start010), `sims/diag_*`, `sims/drag_*`,
  `sims/sill_np1`, `sims/sill_np4`, `sims/sill_k1_rsttest`.

## 4. Where things stand (2026-11-28)

- **Amchitka sill** (`sims/sill_k1_day`): half a K1 cycle ran clean. Lee-side jet, jump and overturning eddies, still
  mixing at slack. Open: a surface-heavy current across the whole box that persists at slack (blocking, or edges
  trapping internal waves?). Details: memory `amchitka-incremental-plan.md`, `building_intuition/Context.md` log.
- **Building intuition**: Q1-Q7 done (`building_intuition/Notes.md`). The user is writing up what they learned
  (`Thoughts.md`, theirs) and then wants sims and movies to show the ideas.
- **Lessons that cost time**: when NTIMES grows, BRY_END in make_inputs.py must grow too (a smoke run cannot catch it);
  restarts are not seamless (no w in the restart file); NBQ_PERF gets w wrong on slopes, use NBQ_PRECISE.

## 5. How the user works

Summarised from memory; the files have the reasons.
- Propose and wait before anything that writes, builds or runs. Read-only looks are fine. Commit only when told, per
  commit; never push unless asked.
- One change per step, prediction written before the run and never edited, label everything measured / theory / guess,
  correct mistakes out loud.
- Not an expert; building intuition toward fish-habitat research. Explain step by step with the physical picture and
  numbers from their own sims. Actual-density movies (`make_density_movie.py --full`) read best.
- Chat voice: Lift, per CLAUDE.md, in chat only.
