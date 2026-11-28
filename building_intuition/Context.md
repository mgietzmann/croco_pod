# Context for running the intuition sims

For whoever (a later Claude session, or the user) picks this up. [Notes.md](Notes.md) holds the questions and results;
this file holds how to run them.

## Purpose

Artificial, small CROCO v2.1.3 cases that answer one question each. The report at the end is Notes.md, with the config,
inputs and scripts needed to reproduce every run. The Amchitka Pass run (`../sims/amchitka_incremental`) is separate: it
checks the setup against a peer-reviewed paper.

## Layout

    building_intuition/
      Notes.md               questions, sims, results (the report)
      Context.md             this file
      qNN_short_name/        one folder per question
        sim_a_short_name/    one folder per sim: config, inputs script, plotting scripts, outputs
        sim_b_short_name/

Each sim folder is self-contained and starts from `sims/amchitka_incremental` (cppdefs.h, param.h, croco.in, jobcomp,
build_and_run.sh, make_inputs.py, make_movie.py) unless the question says otherwise. Its `.gitignore` is `*` with `!`
exceptions for those source files, as in the existing sim folders, so NetCDF output, logs, movies and the build are not
tracked. Figures needed by the report have to be un-ignored one by one.

## Rules while the user is away

1. Run only sims listed in part 3 of a question whose status is `approved`. Nothing else is built or run.
2. One sim at a time, in queue order. Start the next one when the previous one ends. Do not start while another CROCO
   run is going, unless the user says so.
3. Before each run: check the sim folder matches part 3, check disk space, do a short smoke run (100-200 steps).
4. After each run: record the actual time, the final state (finished, or blew up and when), the figures and movie, and
   fill in part 4 except "Explanation, in my own words", which is the user's.
5. If a run fails: record the step, time and place of the failure, look at it read-only, write down what was found, and
   go on to the next sim that does not depend on it. Do not change physics, keys or numerics to make it pass.
6. Expectations in part 3 are not changed after a run starts. Wrong ones stay visible.
7. Mark every statement as measured, theory or guess. Say what was not checked.
8. Do not commit or push. The user commits each step, or says so each time.
9. Do not edit /opt/croco, the toolchain, or `sims/amchitka_incremental`.
10. Keep the queue table and the log below up to date after every event.

On 2026-11-25 the user agreed to the standing permission: run the sims of approved questions one at a time, on a
failure look, write it down and move on, no physics changes to make a run pass, no commits. The other rules are the
user's working style plus proposals. Figures and movies the report needs are un-ignored, the rest stays out of git.
The queue needs this session and the user's Mac to stay awake; the user keeps the Mac on and the lid open.

## Cost

Serial, NBQ_PRECISE, CSOUND_NBQ 520, NDTFAST 10, dt 0.3 s, N = 550, dx 20 m, output included (measured):

| Columns (LLm0) | Steps | Time | ms per column per step |
|---|---|---|---|
| 55 | 6000 | 213 s | 0.65 |
| 110 | 6000 | 513 s | 0.78 |
| 220 | 6000 | 1007 s | 0.76 |
| 400 (N = 140, dx 10 m, building_intuition) | 200 | 12.7 s (smoke test) | 0.16 |

Estimate: time = columns x steps x (N / 550) x 0.76 ms. This is a scaling guess for other N, dx and NDTFAST; a run in
the older settings cost 0.031-0.033 us per cell per fast step at dx 2 m (see the incremental Notes.md). 8 cores on an
M1 MacBook Air (4 fast, 4 slow); 10 GB of memory visible to the container; three runs at once were each about 1.8 times
slower. Disk: 155 GB free on 2026-11-25; a 220-column, 550-level history of 301 records is 2.2 GB.

## What is known about the setup

`../sims/amchitka_incremental/Notes.md` has the evidence. In short: use NBQ_PRECISE on slopes (NBQ_PERF gets w wrong);
CSOUND_NBQ about 5 sqrt(g H); open edges need OBC_M2SPECIFIED and OBC_TSPECIFIED; a 4400 m wide box keeps the edge drift
of the 100 m bump case under 1% of the mean flow over 30 minutes.

Unexplained and possibly relevant: vertical stripes in w, about 157 m apart, that grow with box width; the density
garbage from OBC_TORLANSKI; why the older 20 m Amchitka run blew up.

## Queue

| Order | Sim folder | Status | Started | Ended | Actual time |
|---|---|---|---|---|---|
| 1 | q01_single_k/sim_a_reference | done | 14:53 | 15:00 | 6m19s |
| 2 | q01_single_k/sim_b_no_current | done | 15:01 | 15:08 | 6m58s |
| 3 | q02_vary_n/sim_a_n014 | done | 15:08 | 15:16 | 6m15s |
| 4 | q02_vary_n/sim_b_n0112 | done | 15:16 | 15:23 | 6m18s |
| 5 | q02_vary_n/sim_c_n008 | done | 15:23 | 15:30 | 6m09s |
| 6 | q02_vary_n/sim_d_n004 | done | 15:30 | 15:37 | 6m09s |
| 7 | q03_vary_height/sim_a_h1p25 | done | 15:37 | 15:44 | 6m07s |
| 8 | q03_vary_height/sim_b_h5 | done | 15:44 | 15:51 | 6m16s |
| 9 | q03_vary_height/sim_c_h10 | done | 15:51 | 15:58 | 6m11s |
| 10 | q03_vary_height/sim_d_h20 | done | 15:58 | 16:05 | 6m28s |
| 11 | q04_slowing_u/sim_a_zero_at_140m | done | 01:27 | 01:49 | 19m46s |
| 12 | q04_slowing_u/sim_b_zero_at_top | done | 01:49 | 02:11 | 19m58s |
| 13 | q05_rising_n/sim_a_ramp | stopped at 3000 s (boundary file too short) | 02:11 | 02:22 | 10m14s |
| 14 | q05_rising_n/sim_b_control | stopped at 3000 s (boundary file too short) | 02:22 | 02:33 | 9m53s |
| 15 | q06_ramp_aloft/sim_a_ramp_at_80m | done | 13:01 | 13:23 | 20m35s |
| 16 | q07_taller_bumps/sim_a_h5 | done | 13:27 | 13:49 | 20m24s |
| 17 | q07_taller_bumps/sim_b_h7p5 | done | 13:49 | 14:11 | 20m14s |

After the ten: user request 2026-11-25, real sill (`../sims/amchitka_incremental`) with the K1 tide on, 10 minutes
(2000 steps, about 24 min serial), only to see whether it blows up. Nothing else changes from the still run: f = 0 and
v = 0 (user's decision), u at the edges = 0.137 sin(sigma t) with sigma = 7.292e-5 1/s (peak 0.55 m/s at the 274 m ridge
top). Needs an edge-forcing change in make_inputs.py; rule 9 is waived for this run only. Keep the still output under
another name first. If it survives, a longer run waits for the user (tonight). Do not commit.

## Log

Newest first. One line per event.

- 2026-11-27 17:17: ../sims/sill_k1_day (half K1 cycle, 43200 s, 4 ranks) finished: MAIN: DONE, no NaN, 25.2 h wall.
  Edge ubar within 1e-4 m/s of the target throughout. Max |u| 1.46 m/s, max |w| 1.16 m/s, both on the lee side
  (x 9.8-11 km). Overturning eddies 100-300 m across fill the lee side from about peak flood and reach near the surface;
  inversions do not die away at slack (33,000 cells at 43200 s). Grid-scale share of w (2dx in x) 0.15-0.25 after peak,
  0.00-0.02 in z, not growing. Not explained: a surface-intensified current of 0.2-0.5 m/s across the whole box that
  stays at slack (depth-mean 0); possibly deep water blocked below the ridge top, or internal waves trapped by the edges
  (OBC_TSPECIFIED, no M3 edge condition). Movies day_w.mp4, day_density_full.mp4.

- 2026-11-26 14:11: Q7 both done (MAIN: DONE, no NaN). Part 4 filled in; Thorpe and density_full movies made. 7.5 m run:
  edge current drifted up to 0.07 m/s near the floor (noted as a caveat).

- 2026-11-26 13:27: Q7 smoke runs passed (1000 steps each, 13:25 and 13:26); sim a (5 m) started, sim b queued after it.
- 2026-11-26 13:23: Q6 done (MAIN: DONE, 20m35s, no NaN). Part 4 filled in; density_full movie made.

- 2026-11-26 13:07: Q7 approved by the user (Q4 sim a with h0 = 5 and 7.5 m). Folders built from Q4 sim a, only H0
  changed; inputs written. Smoke runs wait until Q6 ends (one CROCO run at a time).

- 2026-11-26 13:01: Q6 approved by the user (Q5 sim a with the N ramp moved up to start at 80 m; no control rerun).
  Folder built from Q5 sim a, BRY_END 6600, analyze.py and analyze_break.py taught ZB (ramp base, default 0). N read
  back from the density checked. 200-step smoke passed (12.5 s). Run started with run_queue.sh.

- 2026-11-26 03:00: Part 4 of Q4 and Q5 filled in. Density movies made for all four (make_density_movie.py gained
  --zlev, equal-density lines by starting height, and --frames). Not redone: Q5 to 6000 s, waits for the user.
- 2026-11-26 02:33: queue ended. Q4 a and b: MAIN: DONE at 6000 s. Q5 a and b: stopped at 3000 s with "ERROR in get_bry:
  cannot read variable 'bry_time'". Cause (read-only): BRY_END = 3000 in both Q5 make_inputs.py, kept from the
  reference; Q4 had it raised to 6600. Set-up mistake, not a blow-up; outputs to 2988 s are fine and were analyzed.
  The smoke runs (200 steps) could not catch it. Disk 155 GB free.

- 2026-11-26 01:27: Q4/Q5 smoke runs passed (no NaN; Q4 a edges within 1.3e-3 m/s of the sheared profile over 300 s,
  not drifting). analyze_break.py copied into each folder as analyze.py. Queue started (run_queue.sh, sims 11-14).

- 2026-11-26: Q4 and Q5 approved by the user; four folders built from the reference (make_inputs.py changed as in
  Notes part 3, NTIMES 20000). Smoke runs: 200 steps each, 1000 steps for Q4 sim a to check that the edges hold the
  sheared profile.

- 2026-11-25 16:55: ../sims/sill_k1_night prepared for the user's night run (4 ranks, 46000 steps, history every 60 s, restart
  every 2000 steps); 200-step smoke equals sill_np4 exactly. Timing: serial 2m30s, 4 ranks 2m05s (200 steps), same answer.
  Restart test (sims/sill_k1_rsttest, from 480 s): not seamless. The restart file holds no w (EXACT_RESTART code does not either),
  so w starts at 0 and the run differs from the continuous one by up to 1.7e-3 m/s in u (7%) and 18% (30 s) to 11%
  (120 s) in rms w; zeta by 2e-3 m (40-54%, not decaying over 120 s).
- 2026-11-25: rule 3 was not followed for sims 2-10: only the reference got a smoke run (run_queue.sh starts each sim directly).
- 2026-11-25 16:36: user asked for a serial against 4-rank timing of the real sill (200 steps each, ../sims/sill_np1, sill_np4).
- 2026-11-25 16:33: K1 sill run finished, 26m32s wall (analysis scripts ran alongside), MAIN: DONE, no NaN. At 600 s max |u|
  0.0240 m/s (ridge top), max |w| 6.4e-3, no density inversions, grid-scale roughness 10% of max w and not growing. Edge u
  matches the target. The forcing is still only 0.006 m/s at the edge, 4% of the peak: this says it starts cleanly, not that
  it survives the full tide. The long run waits for the user.

- 2026-11-25 16:10: K1 sill run started in ../sims/amchitka_incremental (serial, 2000 steps). Still outputs renamed *_sill_still.
- 2026-11-25 16:05: sims 2-10 finished, all reached MAIN: DONE. Part 4 of Q1-Q3 filled in from compare.py (new) and
  make_summary_figure.py (new). compare.py replaces the analyze.py fit heights: analyze.py gave NaN for h0 >= 5 m because
  the first height is below the crests. The 300 s times in analyze.py alias the 152 s slosh; see Notes.

- 2026-11-25: reference sim finished (6m19s, clean). omega from the tilt is 0.97-1.02 of U K at 1200-1800 s. Surface
  slosh of about 0.1 m after the ramp stays for the whole run; the wave reaches the surface by 1800 s. Sims 2-10 started
  with run_queue.sh (log in queue.log).
- 2026-11-25: user asked for a 10 minute K1 run on the real sill after the ten sims.
- 2026-11-25: Q1-Q3 approved by the user (quarter-size, N = 0.02). Folders written, reference built, 200-step smoke test
  passed (12.7 s). Plan: run the reference first, check it, then the other nine in queue order.
- 2026-11-25: user agreed to the standing permission and to un-ignoring the report's figures.
- 2026-11-25: folder created, no questions yet. A real-sill still run (`sims/amchitka_incremental`) was running.
