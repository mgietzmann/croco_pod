---
name: working-style-amchitka
description: How the user likes to work on the CROCO runs - one change, predict first, explain physically, commit only when told
metadata:
  type: feedback
---

- Commit only when the user says so, for each commit. Commit the exact files of the run that passed.
- Small steps: one change (or one clear idea) per sim, unless the user asks for several; parallel runs are welcome (about
  3 at once on the M1, each about 1.8x slower). Size of the grid goes last; physics first.
- Before "fixing", find out WHAT is going wrong physically (measure: location, period, growth, energy). The user rejected
  flipping switches to see what sticks. State a prediction before a run and report whether it held.
- Make the video(s) with each run and link them; say which I looked at. Smoke test (100-200 steps) before a full run.
- Plain, honest language: say what is proven, guessed, untested; correct mistakes out loud.
- Notes.md in the sim folder is the user's; add to it when asked.

**Why:** the user is building intuition and wants to trust each step. They caught me adding unrequested things (ubar, MPI
as a step, premature commits) and "flipping switches".
**How to apply:** propose, predict, run, report against the prediction, ask. Related: [[ask-before-running]],
[[amchitka-incremental-plan]].
