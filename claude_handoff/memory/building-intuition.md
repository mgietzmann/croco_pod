---
name: building-intuition
description: "building_intuition/ (repo root) - user's question-driven folder of small CROCO sims to run while they are away; Notes.md = report, Context.md = run rules and queue"
metadata:
  node_type: memory
  type: project
  originSessionId: f999ec90-8071-4f02-95af-26c4d316bc4e
  modified: 2026-11-28T23:43:07.814Z
---

Started 2026-11-25. `/workspaces/croco_pod/building_intuition/Notes.md` holds questions in four parts: (1) the question,
(2) why it matters to the user's fish habitat research (details not recorded anywhere; ask, do not invent), (3) sims with
expected run times, (4) results vs expectations, filled in after runs (the user wants to explain the results too).
`Context.md` there has run rules, cost table, queue and log: read it first when running unattended. One folder per sim,
gitignored like the other sims. Goal: a reproducible report after a few days.

**Why:** the user wants intuition from artificial cases while the Amchitka run ([[amchitka-incremental-plan]]) checks the setup.
**How to apply:** run only sims of questions marked approved, one at a time; no commits without being told
([[ask-before-running]]); predictions written before runs ([[working-style-amchitka]]). User agreed 2026-11-25 to the
standing permission (approved sims, one at a time; on failure write it down and move on; no physics changes, no commits)
and to un-ignoring only the figures the report needs.

State 2026-11-26 03:00: Q1-Q5 have results in Notes.md. Q5 runs stopped at 3000 s because BRY_END was left at 3000 in
their make_inputs.py; a rerun to 6000 s (BRY_END 6600) waits for the user. Lesson: when NTIMES changes, check BRY_END
too (a 200-step smoke run can't catch it).

State 2026-11-28: Q1-Q7 done with part 4 filled in; configs and scripts committed by the user; outputs (.nc, movies) are
not in git. Not done: Q5 rerun to 6000 s, harmonics 2K-vs-height test, thorpe.py "column overturns" wording fix.
Scripts at building_intuition/: make_density_movie.py (--full, --zlev, --xlim/--ylim, --frames), thorpe.py,
show_overturns.py, make_ray_figure.py, analyze_break.py (copied per folder as analyze.py), compare.py, run_queue.sh.
The user's own note is Thoughts.md (repo root); leave it alone unless asked.

Plan stated 2026-11-26: after Q7, the user writes up what they learned as one train of thought with conclusions for
their research; afterwards we design sims/movies to show those ideas. Q6 (ramp moved to 80 m) and Q7 (taller bumps
on Q4 a) added that day. User finds `make_density_movie.py --full` (actual density, colour per N m of starting
height) much easier to read than density-change movies: prefer it for showing results.
