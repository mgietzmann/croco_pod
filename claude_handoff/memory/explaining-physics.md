---
name: explaining-physics
description: "How the user likes physics explained - step-by-step derivations, physical picture, numbers from their own sims, theory vs measured labels"
metadata:
  node_type: memory
  type: feedback
  originSessionId: f999ec90-8071-4f02-95af-26c4d316bc4e
  modified: 2026-11-28T23:42:47.602Z
---

The user (not an expert; building intuition toward fish-habitat research) learns best from:
- Derivations one step at a time when asked "why" (e.g. lee-wave circle k^2 + m^2 = N^2/U^2 from the internal-wave
  dispersion relation plus a Doppler shift; group velocity as the k-space gradient; wave action -> E ~ 1/|omega_w|).
  They ask follow-ups line by line ("why is there a minus sign", "why U here"), so do not skip algebra steps.
- A physical picture next to each equation (spring of stiffness N^2, treadmill for parked crests, traffic jam for
  energy pile-up, packets/photons for wave action).
- Numbers from their own sims (Q1/Q4: U 0.25 m/s, N 0.02 1/s, 160 m bumps, h0 2.5 m), labelled as "my arithmetic"
  vs measured.
- Gentle correction when the premise is off (e.g. group velocity is perpendicular to k only in the water frame;
  for a parked lee wave it is parallel to k in the ground frame; "k grows with N" -> no, k is fixed, m grows).
- Movies of actual density (`building_intuition/make_density_movie.py --full`) over density-change movies.

**Why:** they said "Cool I get this now" after the step-by-step versions; they caught loose claims before.
**How to apply:** answer the exact question first, derive in numbered steps, label theory/measured/guess, tie back to
their runs. Related: [[working-style-amchitka]], [[building-intuition]].
