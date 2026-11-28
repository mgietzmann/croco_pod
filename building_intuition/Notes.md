# Building intuition

Small, artificial CROCO cases, each set up to answer one question. Each question has four parts: the question, why
it matters, the sims, and what we found. Parts 1-3 and the expectation are written before anything runs; part 4 is
filled in afterwards. [Context.md](Context.md) holds the working rules, the cost estimates and the run queue.

## Questions

| # | Question | Status | Sims (done / total) |
|---|---|---|---|
| Q1 | Does a single-wavenumber bottom make one internal wave frequency? | results in | 2 / 2 |
| Q2 | Does the wave disappear as N drops? | results in | 4 / 4 |
| Q3 | Does a taller bottom raise the amplitude but not the frequency? | results in | 4 / 4 |
| Q4 | Does a current that slows with height make the wave break? | results in | 2 / 2 |
| Q5 | Does stratification that strengthens with height make the wave break? | results in (runs cut at 3000 s) | 2 / 2 |
| Q6 | Is Q5's near-floor breaking caused by the N ramp starting at the bumps? | results in | 1 / 1 |
| Q7 | With a slowing current, do taller bumps overturn lower, sooner and harder? | results in | 2 / 2 |

Status is one of: draft, approved, running, results in, explained.

## To learn

- **Harmonics: what they are and how they arise.** A pure sine bottom at wavenumber K gives back a pure sine wave
  only while the bumps are small. Taller bumps add parts at 2K, 3K (80 m and 53 m here), because the wave changes
  the flow it rides on: terms like u' times the slope of the wave turn sin x sin into a part at twice the wavenumber.
  So the second harmonic should grow like h0 squared and its ratio to the main wave like h0. Seen in Q3: 4%, 9%, 21%
  for h0 = 1.25, 2.5, 5 m, then 160% at 10 m. Things to understand: where the products come from in the equations;
  why the ratio jumps at 10 m; whether the near-cutoff guess holds (2 U K = 0.98 N, so the second harmonic's energy
  goes out almost flat and may pile up near the floor; in Q2 sim a, where 2 U K is above N, it is only 3%).

## Common setup for Q1-Q3

Approved 2026-11-25. All sims use this setup unless a row says otherwise. Quarter-size geometry and a large N keep the
runs short; the ratios that matter (U K / N, N h0 / U, slope) are what they would be for a larger, less stratified case.
N = 0.02 1/s is far stronger than the real pass, so do not read the Amchitka case into these numbers.

- Box 4000 m wide (400 columns, dx 10 m), 280 m deep, N = 140 levels (2 m). Open west and east edges with the current
  pinned (OBC_M2SPECIFIED, OBC_TSPECIFIED), f = 0, no drag, no explicit viscosity or diffusion, NBQ_PRECISE, CSOUND_NBQ
  270 m/s, NDTFAST 10, dt 0.3 s, 6000 steps (1800 s).
- Bottom: 6 full bumps, h = 280 - h0 sin(Kx), wavelength 160 m (K = 0.0393 1/m), in the middle, with one cosine-tapered
  wavelength at each end and flats beyond. It is a packet, so its spectrum has a narrow spread around K.
- Current U = 0.25 m/s, depth-uniform at the edges, half-cosine ramp over 300 s, then steady. Water moves 450 m
  (about 3 bumps) over the run, so the middle of the packet does not get fresh water.
- Uniform stratification: density increases linearly with depth (N = 0.02 1/s is 11.5 kg/m3 top to bottom).
- Reference: U = 0.25, N = 0.02, h0 = 2.5 m. omega = U K = 0.00982 rad/s (period 640 s), U K / N = 0.49, N h0 / U = 0.2.
- Frames: a fixed point over the bumps sees a steady pattern. The water feels omega = U K. So omega is found from the
  vertical wavenumber m: project w on the bottom wavenumber K, read m from the phase change with height, and compute
  omega = N K / sqrt(K^2 + m^2). It should equal U K.
- Theory (linear, f = 0): m^2 = N^2 / U^2 - K^2. Positive: travels up, phase lines lean upstream. Negative: decays with
  height at rate sqrt(K^2 - N^2 / U^2). The change is at N = U K = 0.0098. w at the floor is U K h0.
- Clean window: the fastest internal wave (N H / pi = 1.8 m/s) can reach an edge and return to the middle of the packet
  after about 2250 s, later than the run. The wave front rises at about 0.11 m/s, so about 160 m by the end.
- Where a wave has passed, theory says the current there slows: about 2% at the reference h0, 8% at 5 m, 32% at 10 m.
  Pinning the depth average does not undo this.

### Q1. Does a single-wavenumber bottom make one internal wave frequency?

Status: results in

**1. Question.** The bottom has one wavelength (K) and the current is U, so the water should feel one frequency,
omega = U K. Does that happen when U K is below N?

**2. Why it matters to the fish habitat research.** (to be written)

**3. Sims.** Expectations are written before running and are not edited afterwards.

| Sim folder | What differs | Expected result | Expected run time | Actual run time |
|---|---|---|---|---|
| q01_single_k/sim_a_reference | Reference (U = 0.25, N = 0.02, h0 = 2.5) | Vertical wavelength about 90 m, so omega within 10% of U K. w near the floor about 0.0245 m/s. Phase lines lean upstream. Second harmonic below 10% of the first | 6.5 min | 6m19s |
| q01_single_k/sim_b_no_current | U = 0 | No wave, only the error of the sloped levels at rest: below 1e-5 m/s | 6.5 min | 6m58s |

**4. Results.**

Values are means over 1200-1800 s (about 4 slosh periods), by compare.py, unless a time is given. w is the part of the vertical velocity at the bottom wavenumber K. Figure: [summary_q1_q3.png](summary_q1_q3.png). Every sim has w.mp4 and w_frames.png in its folder.

- What we found (measured values, figures, movies):
    - Reference: vertical wavenumber m = 0.0707 (standard deviation 0.0014), theory 0.0697. omega = 0.989 of U K from the
      tilt alone. Early times do not agree (1.30 at 600 s, 1.06 at 900 s), because the wave is still arriving.
    - w at 10 m above the mean floor 0.0245 m/s, as expected (0.0245). Phase lines lean upstream.
    - Second harmonic over first at 20 m: 0.15, 0.16, 0.08 at 1200, 1500, 1800 s. Averaged over 10-90 m and over time: 0.086.
    - No current: largest |w| 6e-12 m/s at 1800 s.
- Against the expectation (confirmed, contradicted, or unclear, for each sim):
    - Reference, omega within 10% of U K: confirmed. w near the floor: confirmed. Lean: confirmed.
    - Reference, second harmonic below 10%: unclear. Two of three times at 20 m are above it and the average is below it.
    - No current, below 1e-5: confirmed (6e-12). So the slope-related rest error of the Amchitka bump case does not appear
      here; this case has smaller slopes, no drag and no diffusion, and which of these matters was not tested.
- Explanation, in my own words:
- Open points and caveats:
    - The second harmonic may be large because 2 U K = 0.0196 is 0.98 of N, almost the cutoff, where its energy moves up
      very slowly and can pile up near the floor. Theory predicts m = 0.015 for it and the measured value is
      0.018 (standard deviation 0.0075). In Q2 sim a, where 2 U K is above N, it is about a third as large (0.030 of the
      first). This fits but does not prove the explanation.
    - The surface sloshes end to end (period 152 s, about +-0.1 m) for the whole run and the mid-box current swings by
      +-0.021 m/s around 0.251 (8%). The pinned edges reflect it. It sits in every sim alike.
    - The analyze.py times (every 300 s) are almost exactly two slosh periods apart. The fall of the mean low-level current
      in its log (0.267 to 0.249) is mostly the slosh seen that way, not the waves slowing the current.
    - The wave reaches the surface by 1440-1800 s, sooner than the 160 m I expected, so the last records at high levels
      may contain a reflection. The 10-90 m fits were not checked for this.
- To reproduce: sim folders in q01_single_k, setup described above, commit 58592ce plus the uncommitted folder.
### Q2. As N drops and everything else stays the same, does the wave disappear?

Status: results in

**1. Question.** With U and K fixed, omega = U K is fixed at 0.00982 rad/s. What happens to the wave as N falls towards
and below that value?

**2. Why it matters to the fish habitat research.** (to be written)

**3. Sims.** The reference (N = 0.02) comes from Q1 sim a.

| Sim folder | What differs | Expected result | Expected run time | Actual run time |
|---|---|---|---|---|
| q02_vary_n/sim_a_n014 | N = 0.014 (U K / N = 0.70) | Travels up; vertical wavelength about 157 m | 6.5 min | 6m15s |
| q02_vary_n/sim_b_n0112 | N = 0.0112 (0.88) | Travels up; vertical wavelength about 291 m, so only part of one wave fits in the depth | 6.5 min | 6m18s |
| q02_vary_n/sim_c_n008 | N = 0.008 (1.23) | Does not travel; decays over about 44 m, no tilt | 6.5 min | 6m09s |
| q02_vary_n/sim_d_n004 | N = 0.004 (2.45) | Does not travel; decays over about 28 m (N = 0 would give 25 m) | 6.5 min | 6m09s |

The disturbance should stay in all four: it stops travelling upward rather than vanishing.

**4. Results.**

Values are means over 1200-1800 s (about 4 slosh periods), by compare.py, unless a time is given. w is the part of the vertical velocity at the bottom wavenumber K. Figure: [summary_q1_q3.png](summary_q1_q3.png). Every sim has w.mp4 and w_frames.png in its folder.

- What we found (measured values, figures, movies):

  | Sim | U K / N | m (1/m) | theory m | omega / U K | decay rate (1/m), theory in brackets |
  |---|---|---|---|---|---|
  | reference, N = 0.02 | 0.49 | 0.0707 | 0.0697 | 0.989 | 0.001 (0) |
  | a, N = 0.014 | 0.70 | 0.0389 | 0.0399 | 1.013 | -0.003 (0) |
  | b, N = 0.0112 | 0.88 | 0.0208 | 0.0216 | 1.008 | 0.000 (0) |
  | c, N = 0.008 | 1.23 | -0.005 (std 0.006) | none | not a wave | 0.0098, std 0.0034 (0.0228) |
  | d, N = 0.004 | 2.45 | 0.006 (std 0.009) | none | not a wave | 0.035, std 0.013 (0.0359) |

    - The decay is fitted over 10-90 m above the mean floor. For the decaying sims omega from the tilt has no meaning; it is
      near N by construction when m is near 0.
    - Near the floor the wave is there in all five: w at K at 10 m is 0.024-0.0245 m/s for the three travelling sims and
      0.0196 and 0.0171 m/s for c and d, which have already decayed some from the floor value of 0.0245.
    - Sim c follows the theory line up to about 30 m above the floor and then flattens into a plateau near 0.009 m/s up to
      80 m, before falling off. Its decay rate at 600, 900, 1200, 1500 and 1800 s is 0.029, 0.015, 0.006, 0.010 and 0.018.
- Against the expectation (confirmed, contradicted, or unclear, for each sim):
    - a and b, travel up with vertical wavelengths of 157 and 291 m: confirmed (161 and 302 m). b has about one
      vertical wavelength in the depth, so its wavenumber is the least certain (std 0.0024).
    - d, decays over 28 m: confirmed on average (28 m), with a large spread.
    - c, decays over 44 m, no tilt: contradicted in part. The decay is slower (about 100 m over 10-90 m) and uneven, and the
      largest tilt is small (m within one standard deviation of zero). The water up to 30 m agrees with the theory.
    - The disturbance stays in all four: confirmed.
- Explanation, in my own words:
- Open points and caveats:
    - A guess for sim c: during the 300 s ramp the current is slower, so for part of it U K < N and some travelling wave is
      launched. Close to the cutoff this leaves very slowly. The plateau at 40-80 m would then be that transient. Not tested;
      a longer ramp or a longer run would tell. Sim d's ramp also passes through U K < N, more briefly.
    - The theory is for a steady, infinite train of bumps; this is a packet of six.
- To reproduce: sim folders in q02_vary_n, setup described above, commit 58592ce plus the uncommitted folder.
### Q3. Does a taller bottom raise the amplitude without changing the frequency?

Status: results in

**1. Question.** With U, K and N fixed, can I raise h0 and get a bigger wave at the same omega? Does this stop working
at some height?

**2. Why it matters to the fish habitat research.** (to be written)

**3. Sims.** The reference (h0 = 2.5 m, N h0 / U = 0.2) comes from Q1 sim a.

| Sim folder | What differs | Expected result | Expected run time | Actual run time |
|---|---|---|---|---|
| q03_vary_height/sim_a_h1p25 | h0 = 1.25 m (N h0 / U = 0.1) | w half the reference, omega unchanged | 6.5 min | 6m07s |
| q03_vary_height/sim_b_h5 | h0 = 5 m (0.4) | w about twice the reference, omega unchanged, harmonics up but small | 6.5 min | 6m16s |
| q03_vary_height/sim_c_h10 | h0 = 10 m (0.8) | w about 4 times, harmonics clearly present; omega shifts as the current in the wave slows | 6.5 min | 6m11s |
| q03_vary_height/sim_d_h20 | h0 = 20 m (1.6) | Linear theory fails: overturning or strong harmonics. Slope 0.79, the steepest so far, so a failed run is possible | 6.5 min | 6m28s |

**4. Results.**

Values are means over 1200-1800 s (about 4 slosh periods), by compare.py, unless a time is given. w is the part of the vertical velocity at the bottom wavenumber K. Figure: [summary_q1_q3.png](summary_q1_q3.png). Every sim has w.mp4 and w_frames.png in its folder.

- What we found (measured values, figures, movies):

  | h0 (m) | N h0 / U | w at K, 10-90 m (m/s) | over U K h0 | w2 / w1 | omega / U K | inverted cells (of 8896) | fastest |w| (m/s) |
  |---|---|---|---|---|---|---|---|
  | 1.25 | 0.1 | 0.0127 | 1.04 | 0.04 | 1.000 | 0 | 0.015 |
  | 2.5 (reference) | 0.2 | 0.0254 | 1.04 | 0.09 | 0.989 | 0 | 0.031 |
  | 5 | 0.4 | 0.0491 | 1.00 | 0.21 | 0.958 | 0 | 0.076 |
  | 10 | 0.8 | 0.0391 | 0.40 | 1.6 | 1.076 | 23 | 0.20 |
  | 20 | 1.6 | 0.0289 | 0.15 | 1.8 | 1.206 | 36 | 0.23 |

    - h0 10 and 20 m are fitted over 80 m starting at h0 + 2 m, because lower heights are below the crests. For 20 m the band
      starts at 22 m, so it is not the same band of water as for the others.
    - "Over U K h0" is the linear theory with no change at that height. It is 1.0 at the three smallest h0, then falls.
    - "w2 / w1" is the second harmonic over the first in the same band. It grows in step with h0 at small h0 (0.04, 0.09, 0.21
      for 1.25, 2.5, 5) and jumps above 1 at 10 m, where the second harmonic is bigger than the wave at K.
    - "Fastest w" is the largest of |w| at 600, 900, 1200, 1500 and 1800 s anywhere in the box (the bumps included).
    - Density inversions (tracer lighter below by more than 1e-4) appear only at 10 and 20 m. The flow runs
      backwards there too (lowest u -0.07 and -0.11 m/s in the lowest 30 levels). 99% (10 m) and 92% (20 m) of the reversed
      cells, and 99% and 79% of the inverted ones, lie over the troughs (depth larger than the mean).
    - Local current in the band: 0.269 and 0.292 m/s for h0 10 and 20, against 0.25. Using it instead of U, omega / (u K) is 1.000
      and 1.034. A guess at why it is faster: the water in the troughs is nearly stopped, so the rest has to speed up.
- Against the expectation (confirmed, contradicted, or unclear, for each sim):
    - 1.25 m, half the reference and omega unchanged: confirmed (w 0.5 of the reference, omega 1.00).
    - 5 m, twice the reference, omega unchanged, harmonics up but small: partly confirmed. w is 1.93 times, omega is 4% low, and the
      harmonic is 21%, larger than "small".
    - 10 m, about 4 times, harmonics clearly present, omega shifts: w at K contradicted (0.0391, 1.5 times), harmonics
      confirmed and larger than expected, omega shifted as expected but upward (8%), not downward as a slower current would give. The faster current above may explain it.
    - 20 m, theory fails, overturning, possible failed run: confirmed (w at K is smaller than at 5 m, inversions, reversed
      trough flow). The run did not fail.
- Explanation, in my own words:
- Open points and caveats:
    - From about h0 = 5 to 10 m the answer to the question is "no longer": the wave at K stops growing with h0.
      The change is between N h0 / U = 0.4 and 0.8; where in that gap was not tested.
    - Why the harmonic is so large at 10 m was not established; see Q1 for a near-cutoff guess. The 10 and 20 m results
      also depend on having no drag and no mixing.
    - The expectation that the wave slows the current (2%, 8%, 32% at h0 2.5, 5, 10) was not tested: the differences of the
      lowest 90 m from the depth mean are -0.002, -0.006, -0.014 m/s at the peak and do not persist, but these runs
      are too short and sloshing too much to say.
- To reproduce: sim folders in q03_vary_height, setup described above, commit 58592ce plus the uncommitted folder.
### Q4. Does a current that slows with height make the wave break?

Status: results in (approved 2026-11-26)

**1. Question.** As the wave climbs into slower water its vertical wavelength shrinks (m about N / U) and, because the
upward flux of horizontal momentum is conserved, the lift grows. Does the wave steepen until it overturns?

**2. Why it matters to the fish habitat research.** (to be written)

**3. Sims.** As the reference (N = 0.02, h0 = 2.5 m, 160 m bumps, no drag or mixing), except:

- The current varies with height: U = 0.25 m/s at the mean floor, falling linearly to 0 (sim a: at 140 m, still water
  above; sim b: at the surface). Background Richardson number N^2 / (dU/dz)^2 is 125 (a) and 500 (b), so the sheared
  current itself is stable.
- No ramp: the sheared current is in the interior from t = 0 and the edges are fed the same profile. The edges pin
  only the depth average (OBC_M2SPECIFIED); the shape at each depth follows the default OBC_M3ORLANSKI rule with weak
  nudging, so a current ramped up from rest would stay depth-uniform. Risk: the edge profile drifts. The smoke run
  checks it; if it drifts, the run stops and the user decides (no key change without asking).
- 20000 steps (6000 s).

Theory (linear, slowly varying, f = 0): steepness = m times the lift, with the lift from constant momentum flux
(m k U^2 eta^2 constant). At the floor m = 0.0697, lift 2.5 m, steepness 0.17. "Breaks" here means density
inversions (lighter below by more than 1e-4 kg/m3) more than 20 m above the mean floor, or a measured steepness of 1.
The wave never reaches the height where U = 0 (its upward speed goes to zero there).

| Sim folder | What differs | Expected result | Expected run time | Actual run time |
|---|---|---|---|---|
| q04_slowing_u/sim_a_zero_at_140m | U 0.25 to 0 at 140 m, 0 above | Vertical wavelength 90 m at the floor, 53 m at 50 m, 23 m at 100 m; lift 2.5, 3.0, 4.4 m. Steepness reaches 1 at about 94 m, about 2500 s. Breaks there; nothing above about 100 m | 21 min | 19m46s |
| q04_slowing_u/sim_b_zero_at_top | U 0.25 to 0 at the surface | Slower version: vertical wavelength 53 m at 100 m, 38 m at 150 m, 23 m at 200 m. Steepness 0.35 at 100 m (about 1400 s), 0.58 at 150 m (2800 s), 1 at about 189 m (4900 s). Breaks there, late in the run | 21 min | 19m58s |

**4. Results.**

Both runs reached MAIN: DONE at 6000 s, no NaN. Measured by analyze.py (in each folder; figure analysis.png, numbers
analysis.json): lift, vertical wavelength and steepness at wavenumber K over the middle four bumps, rms or mean over
+-150 s around each time. Inversions: cells lighter below than above by more than 1e-4 kg/m3. Movies: w.mp4 and
density.mp4 (true scale, equal-density lines every 10 m of starting height) with stills in w_frames.png and
density_frames.png, in each folder.

- What we found (measured values, figures, movies):

  Sim a (U = 0 from 140 m up), at heights above the mean floor:

  | | 20 m | 50 m | 86 m | 100 m | 120 m | 150 m |
  |---|---|---|---|---|---|---|
  | theory lift (m) | 2.6 | 3.0 | 3.8 | 4.4 | 6.2 | none |
  | lift at 2400 s | 2.7 | 3.4 | 2.5 | 1.7 | 0.8 | 0.4 |
  | lift at 4200 s | 2.3 | 2.7 | 3.8 | 3.2 | 1.7 | 0.4 |
  | lift at 6000 s | 2.3 | 2.7 | 4.6 | 3.3 | 2.6 | 0.6 |
  | theory steepness | 0.22 | 0.35 | 0.77 | 1.22 | 3.45 | none |
  | steepness at 4200 s | 0.22 | 0.32 | 0.91 | 0.86 | 0.52 | 0.10 |
  | steepness at 6000 s | 0.21 | 0.27 | 1.29 | 1.16 | 0.86 | 0.23 |

    - Vertical wavelength follows the theory: 47-61 m at 50 m (theory 53), and at 100 m it shrinks as the wave fills in,
      50 m (1200 s), 35 (2400), 26 (3600), 18 (6000), theory 23.
    - Largest steepness: 0.67 at 2400 s, 0.98 at 3600 s (72 m), 1.13 at 4800 s, 1.59 at 6000 s (93 m).
    - Inversions: none until 3264 s, then they appear at 68 m and grow steadily to 403 cells at 6000 s. At 6000 s all are
      between 60 and 140 m (248 of them in 80-100 m, median 95 m), none below 60 m and none above 140 m.
    - The wave hardly gets above the still layer: lift at 150 m stays at 0.3-0.6 m, at 200 m 0.1-0.2 m.
    - The mean current over the bumps (averaged over four whole wavelengths) changes by up to 0.025 m/s between 60 and
      120 m by 6000 s, in both directions (+0.025 at 60 m, -0.024 at 100 m, where the starting current is 0.071 m/s).
      Below 40 m and above 140 m the change is under 0.01 m/s.

  Sim b (U = 0 at the surface):

  | | 50 m | 100 m | 120 m | 150 m | 200 m |
  |---|---|---|---|---|---|
  | theory lift (m) | 2.7 | 3.0 | 3.2 | 3.5 | 4.4 |
  | lift at 6000 s | 2.7 | 2.7 | 3.1 | 4.2 | 2.3 (still rising) |
  | theory steepness | 0.24 | 0.35 | 0.42 | 0.58 | 1.22 |
  | steepness at 6000 s | 0.22 | 0.28 | 0.37 | 0.78 | 0.51 (still rising) |

    - Vertical wavelength at 150 m: 33-41 m from 3600 s on (theory 38); at 200 m 27-32 m from 4200 s on (theory 23).
    - Largest steepness: 0.50 (3000 s), 0.66 (4200 s), 0.83 at 6000 s at 165 m. It never reached 1.
    - Inversions: 4 cells at 134-137 m, from 5496 s on, at 6000 s still only 4.

  Edges (both sims): the current at the west and east edges stays within 0.012 m/s of the starting profile over
  6000 s (largest near the floor; 5% of 0.25 m/s), and within 0.013 m/s at x = 600 m upstream. The sheared profile held.

- Against the expectation (confirmed, contradicted, or unclear, for each sim):
    - Sim a, wavelengths 90 / 53 / 23 m: confirmed (about 75-85 / 47-61 / 18-26 m; the floor value is at 20 m, not 0).
    - Sim a, lift 2.5 / 3.0 / 4.4 m: partly. 2.3-2.7 and 2.7 at 20 and 50 m; at 100 m it only reached 3.6 (80%), and the
      largest lift (4.6) is at 86 m.
    - Sim a, steepness 1 at about 94 m at about 2500 s, breaks there: the height is confirmed (inversions centred
      on 95 m, steepness 1.16 at 100 m); the time is contradicted: the wave got there about twice as late
      (first inversion 3264 s, steepness 1 between 3600 and 4800 s).
    - Sim a, nothing above about 100 m: partly. Inversions reach 140 m; above 140 m, where the water is still,
      the wave is almost gone (lift under 0.6 m).
    - Sim b, wavelength 53 / 38 / 23 m at 100 / 150 / 200 m: confirmed within 10-40% (45-63 / 33-41 / 27-32 m).
    - Sim b, steepness 0.35 at 100 m, 0.58 at 150 m, 1 at about 189 m at about 4900 s, breaks there: the first two
      are confirmed (0.28-0.50; 0.54-0.78, larger than the theory); the break is contradicted within 6000 s (largest
      0.83, 4 inverted cells). At 200 m the wave was still growing at the end, so it may break later; not tested.
- Explanation, in my own words:
- Open points and caveats:
    - Why is the wave about twice as late as the theory in sim a? The theory time uses the group velocity of the
      starting current, and the wave front fills in gradually. A guess: near the zero-current height the group velocity
      falls to zero, so the time to get close is long and very sensitive to the current there; the wave itself also
      changes the current there (the up to 0.025 m/s above). Not checked.
    - The inversions start at 68 m, below the 94 m of the theory, and sit mostly at 80-100 m. Whether this is
      breaking in the sense of overturning and mixing, or only folding of the density lines that unfolds again,
      was not checked; the count keeps rising to the end of the run.
    - Lift is below the theory above 86 m in sim a. The theory goes to infinity at the zero-current height; the
      model has a 2 m grid, viscosity and the inversions, all of which cap it. Which one matters was not checked.
    - After about 2250 s, start-up waves reflected at the edges are in the box (no ramp, sudden start). Their size
      was not measured; everything about breaking in sim a happens after that time.
    - The steepness uses m from w and the lift from density at the same wavenumber K; where the wave is breaking
      both are no longer one clean sine wave, so the values above about 1 are only a rough guide.
- To reproduce: sim folders in q04_slowing_u, setup described above, commit 58592ce plus the uncommitted folder.

### Q5. Does stratification that strengthens with height make the wave break?

Status: results in, runs cut at 3000 s (approved 2026-11-26)

**1. Question.** As the wave climbs into stronger stratification its vertical wavelength shrinks (m about N / U), but
the lift falls, because stiffer water is harder to lift with the same momentum flux. Steepness then grows only like
the square root of N, so N has to rise many times over. Can an artificial N profile, squeezed into the small box, make
the wave break?

**2. Why it matters to the fish habitat research.** (to be written)

**3. Sims.** Artificial on purpose. To get a large squeeze in 280 m, the floor is put close to the cutoff (U K / N = 0.73)
so the wave starts with a tall vertical wavelength (170 m), and N then rises 7.4 times. As the reference except:

- U = 0.15 m/s (depth-uniform, 300 s ramp as in the reference), h0 = 9.5 m (slope 0.37).
- Sim a: N = 0.0081 1/s at the floor, rising linearly to 0.060 at 120 m above the mean floor, constant above. Density
  top to bottom 76 kg/m3. Sim b (control): N = 0.0081 everywhere.
- 20000 steps (6000 s).

Theory as in Q4. At the floor: m = 0.037, lift 9.5 m, steepness 0.35 (as in Q3 sim b, which did not overturn), w about
0.056 m/s, N h0 / U = 0.51.

| Sim folder | What differs | Expected result | Expected run time | Actual run time |
|---|---|---|---|---|
| q05_rising_n/sim_a_ramp | N 0.0081 to 0.060 over the lowest 120 m | Vertical wavelength 170 m at the floor, about 21 m at 86 m; lift 9.5 m falling to about 3.3 m. Steepness reaches 1 at about 86 m, about 2700 s. Breaks there, but only just: with h0 = 8 m theory says 0.97 and no break | 21 min | 10m14s, stopped at 3000 s (see part 4) |
| q05_rising_n/sim_b_control | N 0.0081 everywhere | Vertical wavelength 170 m and steepness 0.35 at all heights; no breaking. Reaches the surface after about 3700 s | 21 min | 9m53s, stopped at 3000 s (see part 4) |

**4. Results.**

Both runs stopped at 3000 s (record 250 of 501), not at 6000 s: the boundary file was made for 3000 s (BRY_END
3000 in make_inputs.py, kept from the reference; Q4 had it changed to 6600 s), and CROCO stops with "ERROR in
get_bry: cannot read variable 'bry_time'" when it runs out. No blow-up, no NaN. This was a set-up mistake, not the
model. Everything below is from 0-3000 s; the wave had not reached the top of the box in either run. Measured by
analyze.py and a read-only check of the inversions at all heights; movies and stills as in Q4.

- What we found (measured values, figures, movies):

  Sim a (N rising from 0.0081 to 0.060 over the lowest 120 m):

  | | 20 m | 50 m | 86 m | 100 m | 120 m |
  |---|---|---|---|---|---|
  | theory lift (m) | 5.6 | 4.1 | 3.3 | 3.1 | 2.9 |
  | lift at 1800 s | 7.2 | 3.5 | 0.9 | 0.5 | 0.3 |
  | lift at 2400 s | 7.2 | 4.9 | 1.5 | 0.8 | 0.3 |
  | theory steepness | 0.59 | 0.81 | 1.00 | 1.07 | 1.16 |
  | steepness at 1800 s | 0.96 | 0.58 | 0.19 | 0.08 | 0.06 |
  | steepness at 2400 s | 1.44 | 0.89 | 0.36 | 0.21 | 0.06 |

    - Vertical wavelength at 2400 s: 31 m at 20 m, 35 m at 50 m, 26 m at 86 m, 25 m at 100 m. Theory: 21 m from 86 m up.
    - The largest steepness is near the floor: 0.69 at 1200 s, 0.98 at 1800 s, 1.52 at 2400 s, all at 16-18 m.
    - Inversions start near the bumps and climb: first anywhere at 888 s, above 20 m at 1128 s, above 40 m at 1992 s,
      above 60 m at 2280 s, above 80 m at 2808 s. Count (all heights): 55 at 1200 s, 118 at 1800 s, 286 at 2400 s,
      354 at 2988 s. At 2988 s, 215 of the 354 are in the lowest 20 m, 85 in 40-60 m, 27 in 60-100 m, none above 100 m.
      Nearly all are on the downstream side of a crest (between crest and trough, or the trough).

  Sim b (control, N = 0.0081 everywhere):

    - Lift at 2400 s: 12.4 m at 20 m, 11.7 at 50 m, 9.3 at 100 m, 4.7 at 150 m, 2.0 at 200 m (the wave still filling
      in above 100 m). Theory 9.5 at all heights.
    - Vertical wavelength at 2400 s: 157 m at 20 m, 172 at 50, 212 at 86, 231 at 100 m. Theory 170 m.
    - Largest steepness 0.49-0.56 from 1800 s on, at 16 m.
    - Inversions: 14-30 cells from 1152 s on, all below 20 m (about 4 m above the local floor), on the upstream face
      of the crests. None above 20 m.
  - Near the floor, the lift is about 1.3 times the theory in both sims (sim a 7.2 against 5.6 at 20 m; sim b 12.4
    against 9.5).

- Against the expectation (confirmed, contradicted, or unclear, for each sim):
    - Sim a, vertical wavelength 170 m at the floor, 21 m at 86 m: unclear at the floor (the fit starts at 16 m, where
      it is already 31-48 m); 26-29 m at 86 m, about 25% longer than theory, with the wave not yet fully arrived.
    - Sim a, lift 9.5 falling to 3.3 m: contradicted near the floor (7.2 m at 20 m, 1.3 times theory); not testable
      at 86 m, where the wave had not arrived by 2400 s (1.5 m).
    - Sim a, steepness 1 at about 86 m at about 2700 s, breaks there, but only just: contradicted in where and how.
      It broke, and inversions did reach 80 m at 2808 s, close to the predicted time. But the overturning started at
      the bumps at 888 s and climbed from there, and the measured steepness at 86 m was only 0.36 at 2400 s. The 80 m
      inversions look like the top of the breaking region that grew up from the floor, not the wave squeezing until it
      tipped over at 86 m (guess from the order of the heights; not checked).
    - Sim b, wavelength 170 m and steepness 0.35 at all heights: partly. Wavelength 157-231 m; steepness 0.49-0.56
      near the floor, larger than theory because the lift is.
    - Sim b, no breaking: confirmed above 20 m; there are small inversions below 20 m on the crest faces.
    - Sim b, reaches the surface after about 3700 s: not tested (run cut at 3000 s).
- Explanation, in my own words:
- Open points and caveats:
    - The runs need to be redone to 6000 s with BRY_END 6600 to answer the question as set; the 3000 s runs only show
      the start. Not redone: waits for the user.
    - Why sim a overturns near the bumps, 1.6 times more steeply than the control at the same height (0.98 against
      0.49 at 1800 s)? The pre-run caveat applies: N doubles within one floor wavelength, so part of the wave may
      reflect off the N ramp and add to the upgoing wave near the floor. A second guess: at 16-20 m N is already 0.013-0.016,
      so the bumps are nearer the overturning limit (N h0 / U about 0.9 there, compare Q3's 10 m case at 0.8,
      which had inversions too). Neither checked.
    - The 1.3 times excess of lift over theory near the floor in both sims looks like the 1.4-1.5 times excess of the
      density change in Q1, but nothing links them yet.
    - Clean window for sim a about 900 s (fast modes in N up to 0.060), so most of sim a's run has reflected start-up
      waves in the box. Their size was not measured.
    - analyze.py counts inversions only above 20 m; the counts at all heights above are from a separate read-only check.
- To reproduce: sim folders in q05_rising_n, setup described above, commit 58592ce plus the uncommitted folder.
  BRY_END in make_inputs.py is 3000 s and must be raised to 6600 s to get the full 6000 s.

Caveats known before running (Q4 and Q5):
- The theory assumes U and N change slowly compared with the vertical wavelength. In Q5 sim a, N doubles in less than
  one floor wavelength, so part of the wave may reflect off the N ramp instead of squeezing; the predicted height and
  time are rough.
- At 2 m levels a 21-26 m vertical wavelength has 10-13 levels: resolved, but the grid will damp it somewhat near the
  breaking height.
- Clean window (fastest internal wave to an edge and back to the middle): about 2250 s for Q4, about 900 s for Q5 sim a
  (N up to 0.060, mode speed about 4.4 m/s) and about 5500 s for Q5 sim b. After that, start-up waves reflected at the
  edges are in the box; their size is not known.
- Q4 starts suddenly (no ramp), Q5 is ramped, so the two questions do not start the same way.

### Q6. Is the near-floor breaking in Q5 sim a caused by the N ramp starting at the bumps?

Status: results in (approved 2026-11-26)

**1. Question.** In Q5 sim a the wave broke first just above the bumps (first inversion at 888 s, 12-20 m up), not at
86 m where the theory steepness reaches 1. Is that the wave running into a steep rise in N, which would break it
wherever the rise is, or something that happens only when the rise starts at the bumps (the crests poke into stronger
N; harmonics at 2K and 3K can travel upward from about 9 m and 22 m)? Move the same ramp 80 m up, so the bumps sit in
the control's constant N, and see where it breaks.

**2. Why it matters to the fish habitat research.** (to be written)

**3. Sims.** As Q5 sim a (U = 0.15 m/s depth-uniform with the 300 s ramp, h0 = 9.5 m, 160 m bumps, no drag or mixing),
except N = 0.0081 1/s from the floor up to 80 m above the mean floor, then the same linear rise as Q5 sim a
(+0.00043 1/s per metre) to 0.060 at 200 m, constant above. Density top to bottom 47 kg/m3. 20000 steps (6000 s);
boundary file to 6600 s. Checked before running: N read back from the density is 0.0081 at 40 and 79 m, 0.0168 at 100 m,
0.0594 at 199 m, 0.0603 at 240 m. The Q5 control (sim b) is not rerun (user's decision); its first 3000 s are the
baseline for the bottom.

Theory (linear, slowly varying, f = 0, as analyze.py): below 80 m as the Q5 control (vertical wavelength 170 m, lift
9.5 m, steepness 0.35, energy at 80 m after about 1070 s). In the ramp: vertical wavelength 60 / 38 / 25 / 21 / 16 m and
lift 5.7 / 4.5 / 3.6 / 3.3 / 2.9 m at 100 / 120 / 150 / 166 / 200 m. Steepness 1 at 166 m (where N = 0.045), reached
at about 3740 s.

| Sim folder | What differs | Expected result | Expected run time | Actual run time |
|---|---|---|---|---|
| q06_ramp_aloft/sim_a_ramp_at_80m | N ramp starts 80 m above the mean floor | If the ramp at the bumps caused Q5 sim a's bottom breaking: the bottom stays like the Q5 control (a few inversions below 20 m, none above), and the wave breaks in the ramp, first inversions near 166 m at about 3700-4000 s, earlier and lower if the near-floor lift excess of Q5 (1.3 times theory) carries up. If the bottom still breaks as in Q5 sim a (inversions above 20 m before 1500 s), the bumps and current do it without the ramp. My bet: the first, with breaking in the ramp between 140 and 170 m | 21 min | 20m35s |

**4. Results.**

Run reached MAIN: DONE at 6000 s, 20m35s, no NaN. Measured by analyze.py (analysis.png, analysis.json) and a read-only
count of inversions at all heights. Movies: density_full.mp4 (density itself, one colour per 5 m of the starting
profile, x 1550-2250 m, lowest 220 m, true scale; stills in density_full_frames.png) and w.mp4.

- What we found (measured values, figures, movies):

  Inversions (cells lighter below than above by more than 1e-4 kg/m3), by height above the mean floor:

  | t (s) | below 20 m | 20-80 m | 80-100 m | 100-120 m | 120-140 m | 140-160 m | 160-200 m | above 200 m |
  |---|---|---|---|---|---|---|---|---|
  | 1200 | 10 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
  | 1800 | 33 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
  | 3000 | 16 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
  | 4200 | 1 | 0 | 12 | 67 | 46 | 0 | 0 | 0 |
  | 4800 | 1 | 38 | 91 | 77 | 104 | 37 | 5 | 0 |
  | 6000 | 5 | 115 | 91 | 16 | 32 | 72 | 57 | 4 |

    - Near the floor: 10-33 inverted cells below 20 m between 1176 and 3000 s, then 1-5. None above 20 m before 3708 s.
      Q5 sim b (same N at the floor) had 14-30 below 20 m and none above, over 1152-2988 s.
    - First inversion above 20 m at 3708 s at 115 m above the mean floor (in the ramp, N = 0.023 there). Then above
      120 m at 3912 s, 140 m at 4356 s, 160 m at 4536 s.
    - Lift and steepness at wavenumber K (theory in brackets):

      | height | 50 m | 80 m | 100 m | 115 m | 150 m | 166 m |
      |---|---|---|---|---|---|---|
      | lift at 3600 s (m) | 16.7 (9.5) | 14.7 (9.5) | 6.5 (5.6) | 5.4 (4.7) | 2.2 (3.6) | 1.2 (3.3) |
      | lift at 4800 s (m) | 14.4 | 19.0 | 5.5 | 5.1 | 3.2 | 1.9 |
      | steepness at 4200 s | 0.38 (0.35) | 0.81 (0.35) | 0.83 (0.59) | 1.05 (0.71) | 0.62 (0.92) | 0.41 (1.00) |

    - Largest steepness: 0.93 at 3600 s, 1.25 at 4200 s, 1.29 at 4800 s, all at 115-120 m.
    - Below the ramp the lift is 1.5-2 times the theory 9.5 m (14-19 m at 50-80 m from 2400 s on), against 1.2-1.3
      times in the Q5 control. The measured vertical wavelength at 50 m is 226-388 m against 170 m in theory.
    - In the movie: large, steep, tilted waves fill the constant layer; the first S-folds appear at about 115 m in
      the ramp (3708 s). From about 4800 s large rolls form at 50-80 m, below the ramp, over the downstream bumps
      (x 1900-2250 m), which is the 20-80 m count above. Near-floor lift falls from 16 to 7 m between 4200 and 6000 s.
- Against the expectation (confirmed, contradicted, or unclear, for each sim):
    - Bottom stays like the Q5 control (a few inversions below 20 m, none above): confirmed until 3708 s. So the early
      near-floor breaking of Q5 sim a needed the ramp to start at the bumps.
    - Breaks in the ramp, first inversions near 166 m at about 3700-4000 s, "earlier and lower if the near-floor lift
      excess carries up": partly. The time is confirmed (3708 s against 3741 s in theory), but the height is lower,
      115 m rather than 166 m; steepness 1 is reached where the theory gives 0.71. The lift there is 1.15-1.25 times
      theory, and the theory lift is reached about 25% lower.
    - My bet, breaking between 140 and 170 m: contradicted for the start (115 m); inversions reach 140-200 m only
      from 4356 s on.
    - Not expected: rolls below the ramp (50-80 m) from about 4800 s.
- Explanation, in my own words:
- Open points and caveats:
    - Lift 1.5-2 times theory below the ramp, with a vertical wavelength there longer than theory, looks like part
      of the wave reflecting off the foot of the ramp (where N doubles within 20 m against a 170 m wavelength) and
      adding to the upgoing wave, a partly standing wave. Guess: not separated into up- and downgoing parts.
    - The late rolls at 50-80 m may come from that piled-up wave, or from energy coming back down from the breaking
      region. Not checked. They are late in the run, long after the clean window (about 900 s), so start-up waves
      reflected at the edges are also in the box.
    - Near-floor lift falling from 16 to 7 m after 4200 s is not explained (breaking above draining the wave,
      reflections, or edge effects).
    - The phase fit for the vertical wavelength assumes one upgoing wave; with a partly standing wave it is not
      reliable below the ramp, so steepness there is rough.
- To reproduce: q06_ramp_aloft/sim_a_ramp_at_80m, setup described above, commit 58592ce plus the uncommitted folder.

Caveats known before running:
- As in Q5 sim a: the theory assumes N changes slowly against the vertical wavelength; at the foot of the ramp the
  wavelength is 170 m and N doubles within 20 m, so part of the wave may reflect there.
- Fast modes in N up to 0.060 make the clean window short (about 900 s, as Q5 sim a); later, start-up waves reflected at
  the edges are in the box, size not measured.
- At 166 m the vertical wavelength is 21 m, about 10 levels: resolved, but damped somewhat.

### Q7. With a current that slows with height, do taller bumps make the wave overturn lower, sooner and harder?

Status: results in (approved 2026-11-26)

**1. Question.** In Q4 sim a (h0 = 2.5 m) the wave overturned at 80-100 m, about 1.3-2 times later than the theory
time. The lift is proportional to h0 while the vertical wavelength does not depend on it, so the theory steepness is
h0 times the Q4 sim a curve. Do taller bumps move the overturning down and earlier as that predicts, and do the
overturns get bigger and the mixing estimate larger?

**2. Why it matters to the fish habitat research.** (to be written)

**3. Sims.** As Q4 sim a (U = 0.25 m/s at the mean floor falling linearly to 0 at 140 m, still above, no ramp; N = 0.02;
160 m bumps; no drag or mixing; 20000 steps, 6000 s; boundary file to 6600 s), except the bump amplitude h0. Q4 sim a
is the 2.5 m reference.

Theory (linear, slowly varying, f = 0, as analyze.py), with Q4 sim a for comparison:

| h0 | N h0 / U | steepness at floor | steepness 1 at | when | lift there | energy flux up at the floor, and left at that height |
|---|---|---|---|---|---|---|
| 2.5 m (Q4 sim a) | 0.2 | 0.17 | 94.5 m | 2470 s | 4.1 m | 0.134, 0.043 W/m2 |
| 5 m | 0.4 | 0.35 | 68.5 m | 1170 s | 6.6 m | 0.535, 0.27 W/m2 |
| 7.5 m | 0.6 | 0.52 | 47 m | 630 s | 8.8 m | 1.20, 0.80 W/m2 |

Measured in Q4 sim a (for the bets below): first inversion at 3264 s (1.3 times the theory time), steepness 1 at about
4800 s (1.9 times), inversions centred on 95 m; Thorpe L_T median 4.2 m and rho0 int(eps) dz = 0.089 W/m2 at 6000 s
(1.5-2 times the flux left at the breaking height).

| Sim folder | What differs | Expected result | Expected run time | Actual run time |
|---|---|---|---|---|
| q07_taller_bumps/sim_a_h5 | h0 = 5 m | Overturning centred near 69 m (range about 55-90 m), first inversion at 1500-2300 s (1.3-2 times theory). Thorpe L_T median about 7 m (scaled with the lift). Column dissipation estimate of order 0.3-0.5 W/m2. Bottom quiet: no inversions below 20 m (Q3 sim b at 5 m had none) | 21 min | 20m24s |
| q07_taller_bumps/sim_b_h7p5 | h0 = 7.5 m | Overturning centred near 47 m, first inversion at 800-1300 s. L_T median about 9 m. Column dissipation of order 0.8-1.5 W/m2. Bottom: not predicted (between Q3's 5 m, no inversions, and 10 m, inversions and reversed flow in the troughs) | 21 min | 20m14s |

**4. Results.**

Both runs reached MAIN: DONE at 6000 s, no NaN (5 m: 20m24s; 7.5 m: 20m14s). Measured by analyze.py
(analysis.png, analysis.json), thorpe.py (thorpe.png, thorpe.json), and read-only counts of inversions at all heights and of
the mean current over the bumps (averaged over four whole wavelengths, x 1645-2285 m). Movies: density_full.mp4
(density itself, one colour per 5 m of the start, x 1550-2250 m, lowest 180 m, true scale; stills in
density_full_frames.png) and w.mp4, in each folder. Thorpe "overturns per record" counts one per column crossing a fold
(see the Q4 sim a overturns figure), not separate folds.

- What we found (measured values, figures, movies):

  Inversions by height above the mean floor:

  | sim, t (s) | below 20 m | 20-40 | 40-60 | 60-80 | 80-100 | 100-120 | 120-140 | total |
  |---|---|---|---|---|---|---|---|---|
  | 5 m, 1800 | 0 | 54 | 0 | 0 | 0 | 0 | 0 | 54 |
  | 5 m, 2400 | 0 | 30 | 196 | 109 | 0 | 0 | 0 | 335 |
  | 5 m, 3600 | 0 | 22 | 177 | 146 | 165 | 93 | 0 | 603 |
  | 5 m, 6000 | 14 | 68 | 50 | 77 | 194 | 106 | 115 | 628 |
  | 7.5 m, 1200 | 23 | 18 | 0 | 0 | 0 | 0 | 0 | 41 |
  | 7.5 m, 1800 | 20 | 89 | 85 | 95 | 0 | 0 | 0 | 289 |
  | 7.5 m, 2400 | 103 | 136 | 166 | 95 | 68 | 61 | 0 | 629 |
  | 7.5 m, 3600 | 253 | 55 | 83 | 81 | 113 | 50 | 86 | 721 |
  | 7.5 m, 6000 | 180 | 50 | 88 | 39 | 48 | 57 | 63 | 528 |

  Q4 sim a (2.5 m) for comparison: 50 at 3600 s, 403 at 6000 s, all at 60-140 m.

    - First inversion: 5 m at 1344 s at 23 m (a small patch at 20-40 m until about 2000 s), then the main band at 40-80 m
      from 2100-2400 s, spreading up to 140 m by 4800 s. Below 20 m: a first cell at 1452 s, 0 to 14 cells after.
      7.5 m: first at 588 s below 20 m (over the bumps), above 20 m at 864 s, main band 20-80 m by 1800 s.
    - Largest steepness at K: 5 m 0.94 (1800 s, 35 m), 1.35 (2400 s, 59 m), 1.97 (3000 s, 57 m); 7.5 m 1.15 (1800 s,
      60 m), 1.72 (2400 s, 60 m).
    - Mean current over the bumps (starting values 0.232 / 0.214 / 0.179 / 0.143 m/s at 10 / 20 / 40 / 60 m):
      - 5 m: within about 0.03 m/s of the start below 40 m until 4200 s, then 0.19 / 0.15 m/s at 10 / 20 m at 6000 s;
        at 60 m 0.07-0.12 from 2400 s on; at 80 m 0.14-0.17 (started 0.107).
      - 7.5 m: at 10 and 20 m 0.06-0.11 m/s from 3000 s on (40% of the start); a jet of 0.28-0.33 m/s at 30-40 m;
        at 60 m 0.00 +- 0.005 from 4200 s on; at 80 m 0.16-0.18.
    - w at K at the floor (7.5 m): 0.086 m/s at 2400 s, 0.037-0.040 from 3600 s on (0.43 times), in step with the near-floor
      current (0.4 times).
    - Edges: 5 m, the current at the edges and at x = 600 / 3300 m stays within 0.03 m/s of the start (about 10% of 0.25).
      7.5 m: up to 0.06-0.07 m/s at the west and east edges and 0.08 m/s at x = 600 and 3300 m, largest within 15 m of the
      floor, so near the floor the whole box's current changed, not only over the bumps.
    - Thorpe estimate, column total rho0 int(eps) dz (theory flux up from the bumps in brackets): 5 m 0.08 / 0.36 / 0.38 W/m2
      at 2400 / 3600 / 6000 s (0.535 W/m2); 7.5 m 0.15 / 0.57 / 1.32 / 0.20 W/m2 at 1800 / 2400 / 3600 / 6000 s (1.20 W/m2).
      Q4 sim a: 0.089 W/m2 at 6000 s. L_T median: 5 m 6.6, 6.2, 3.2 m; 7.5 m 7.7, 6.9, 4.4, 3.2 m.
    - Stratification averaged over four wavelengths, 6000 s against the start: 5 m 0.88-1.18 in 20 m bands; 7.5 m 1.34 in
      20-40 m, 0.94-1.05 above; Q4 sim a 0.95-1.04.
    - In the 7.5 m movie: steep tilted waves by 1200 s, S-folds and rolls at 20-80 m by 1800-2400 s, a churned layer over the
      bumps at 3600 s, and at 6000 s little wave left: flattened layers, a thick nearly uniform band about 40-70 m up and
      heavy water pooled over the bumps.
- Against the expectation (confirmed, contradicted, or unclear, for each sim):
    - 5 m, overturning centred near 69 m (55-90 m): confirmed for the main band (40-80 m at 2400-3000 s), which then
      spreads up to 140 m. The first small patch at 23 m was not expected.
    - 5 m, first inversion at 1500-2300 s: contradicted, earlier (1344 s, 1.15 times theory); the main band at 2100-2400 s
      falls inside.
    - 5 m, L_T median about 7 m: confirmed early (6.6 and 6.2 m), 3.2 m at 6000 s.
    - 5 m, column dissipation 0.3-0.5 W/m2: confirmed (0.36-0.38 W/m2 from 3600 s on, about 4 times Q4 sim a).
    - 5 m, bottom quiet: confirmed (0-14 cells below 20 m).
    - 7.5 m, overturning centred near 47 m, first inversion at 800-1300 s: confirmed (main band 20-80 m, first above 20 m at
      864 s).
    - 7.5 m, L_T median about 9 m: contradicted, 7.7 and 6.9 m at its peak, then smaller.
    - 7.5 m, column dissipation 0.8-1.5 W/m2: confirmed at the peak (1.32 W/m2 at 3600 s), then down to 0.20 W/m2 at 6000 s
      as the current over the bumps slowed.
    - 7.5 m, bottom not predicted: it overturns over the bumps from 588 s on (100-250 cells below 20 m from 2400 s). So
      between Q3's 5 and 10 m, at N h0 / U = 0.6 with this slowing current, the bumps flip water by themselves.
    - Not expected: at 7.5 m the waves rearranged the current that drives them (near-floor current down to 40%, a jet above,
      a stalled layer at 60 m), and the wave and the breaking weakened after about 3600 s.
- Explanation, in my own words:
- Open points and caveats:
    - The near-floor slowdown in the 7.5 m run is partly box-wide (edges 0.06-0.07 m/s off), so the open edges did not
      hold the sheared profile near the floor in this run. Whether that is the waves' drag reaching the edges (upstream
      influence) or the edge rule giving way was not checked. The over-bump change (0.15 m/s at 10 m) is about twice the
      edge change.
    - The stalled layer at 60 m (current about 0) makes a new zero-current height, lower than the 140 m set up; waves
      would be absorbed there. Guess, not checked.
    - Why the first 5 m inversions are at 23 m, where the theory steepness is about 0.5, was not established.
    - The stratification changes (up to +34%) cannot be split into mixing and layers moved by the changed current.
    - Thorpe values above about 1 W/m2 are near the theory flux from the bumps; the estimate may run high, as in Q4/Q5.
- To reproduce: q07_taller_bumps/sim_a_h5 and sim_b_h7p5, setup described above, commit 58592ce plus the uncommitted folders.

Caveats known before running:
- At 7.5 m the floor steepness is already 0.52 and N h0 / U = 0.6; the slowly varying, small-amplitude theory is
  stretched, and near the bumps the flow may overturn on its own (as Q3 at 10 m), which would mix two kinds of breaking.
- Clean window about 2250 s (sudden start, as Q4); unlike Q4 sim a, the predicted breaking is inside it.
- The Thorpe estimate is per column and treats each fold as turbulence (see Q4/Q5 discussion); the comparison
  between the three heights is more meaningful than the absolute values.

## Template

Copy this block for each question.

### Q0. Short title

Status: draft

**1. Question.** What I want to have a feel for.

**2. Why it matters to the fish habitat research.**

**3. Sims.** What changes between sims, and what stays fixed. Expectations are written here before running and are not
edited afterwards.

| Sim folder | What differs | Expected result | Expected run time | Actual run time |
|---|---|---|---|---|

**4. Results.**

- What we found (measured values, figures, movies):
- Against the expectation (confirmed, contradicted, or unclear, for each sim):
- Explanation, in my own words:
- Open points and caveats:
- To reproduce: (commit and sim folders)
