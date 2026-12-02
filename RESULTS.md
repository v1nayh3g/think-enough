# All results so far

Every number here comes from a CSV in `results/`, and every figure is rebuilt by `figures/make_figures.py`.

- **Hardware:** RTX 4070 laptop GPU.
- **Energy:** GPU-only, measured with Zeus/NVML.
- **Episodes:** 50 per run.
- **Seeds:** design choices were made on seed 41 only. Final tests use seeds 42–44, which were never used for design.

**Words used below**
- **Round:** one CEM iteration. CEM tries 300 plans, keeps the best 30, and refits.
- **Move:** one planning decision. The original planner uses 30 rounds per move.
- **Re-plan every move:** `receding_horizon=1`. The original re-plans only every 5 blocks.
- **Closest-point scoring:** our change. It scores a plan by its closest point to the goal, while the original scores where the plan ends.
- **Controller:** our planner. It stops when the plan stops improving (less than 5% over 3 rounds), or when one more round would miss the 0.3 s deadline.
- **Time-out:** the deadline rule only.

---

## 0. More planning is not always better (`0_budget_sweep/`, figure 0)

PushT, original planner (re-plans every 5 blocks). 16 settings × 3 seeds. Energy is GPU joules per move.

| candidates × rounds × blocks ahead | success % (sd) | ms / move | J / move |
|---|---|---|---|
| 16×3×5 | 10.0 (2.0) | 74 | 2.2 |
| 32×3×5 | 7.3 (4.2) | 79 | 2.9 |
| 32×10×5 | 41.3 (6.1) | 203 | 7.8 |
| 64×3×5 | 9.3 (1.2) | 74 | 3.9 |
| 64×10×3 | 71.3 (11.4) | 123 | 7.6 |
| 64×10×5 | 42.7 (7.6) | 242 | 12.6 |
| 64×10×8 | 21.3 (1.2) | 327 | 19.9 |
| 64×30×5 | 78.7 (5.0) | 583 | 34.5 |
| 128×3×5 | 32.0 (9.2) | 85 | 5.5 |
| 128×10×5 | 76.0 (8.0) | 217 | 16.0 |
| 128×30×5 | 86.0 (5.3) | 586 | 43.9 |
| 300×3×5 | 57.3 (3.1) | 127 | 9.4 |
| 300×10×5 | 83.3 (9.0) | 396 | 30.1 |
| **300×30×3** | **88.0 (9.2)** | 670 | **51.0** |
| **300×30×5 (original)** | **89.3 (2.3)** | 1130 | **94.1** |
| 300×30×8 | 68.7 (7.6) | 1789 | 159.9 |

- **Half the energy, same success:** 300×30×3 does as well as the original.
- **Looking further ahead hurts:** 8 blocks ahead gives worse success and costs more.
- **Too little planning fails:** with 3 rounds, success is about 10%.

Extras (300×30×5, 3 seeds):
- **Half precision (FP16):** 92% at 47 J, about half the energy. The success difference is within noise.
- **Early stop only, 1% tolerance:** 88% at 83 J.

## 1. One change makes re-planning work (`1_replan_fix/`, figure 1)

Seed 41, 300×30. Re-planning after every move with the original scoring makes the robot chase a goal 5 blocks away, and it overshoots.

| Robot | Re-plan every 5 blocks (original) | Every move, original scoring | Every move, closest-point scoring |
|---|---|---|---|
| PushT | 88% | 32% | **96%** |
| TwoRoom | 72% | 62% | **90%** |
| Reacher | 66% | 26% | 52% |

- Closest-point scoring is needed on all 3 robots.
- **Caveat:** on Reacher, re-planning every move still doesn't beat the original (see section 5).

## 2. How much planning does each move need? (`2_effort/`, figure 2)

Every round of every move was logged on seed 41. We counted the rounds a move needs to reach 95% of its final improvement.

| Robot | Moves | Median rounds needed | Share needing 10 rounds or fewer |
|---|---|---|---|
| PushT | 192 | 17 | 26% |
| TwoRoom | 140 | 16.5 | 17% |

- Effort varies a lot from move to move (PushT 4 to 29 rounds, TwoRoom 3 to 30), yet the original always spends 30.
- The first round's cost predicts the need only weakly (r = 0.16), so a simple "easy move" rule was dropped.

## 3. Calibration (`3_calibration/FREEZE.md`)

- With re-planning every move, normal settings need only 1–2 rounds. So harder settings were also picked, by a rule fixed beforehand:
  - **PushT:** 64 candidates instead of 300;
  - **TwoRoom:** goal 50 steps away instead of 25.
- **Controller frozen at:** 5% over 3 rounds, with a 0.3 s deadline.

## 4. Final test: PushT and TwoRoom (`4_final_test/`, figures 3 and 4)

Success % / GPU energy per episode (J). Seeds 42–44. The seed spread is 1–5 points.

| Planner | PushT | TwoRoom | PushT, harder | TwoRoom, harder |
|---|---|---|---|---|
| Original LeWM planner | 89 / 107 | 85 / 111 | 79 / 54 | 55 / 231 |
| Always 2 rounds | 89 / 40 | 92 / 23 | 65 / 24 | 63 / 78 |
| Always 30 rounds | 89 / 395 | 94 / 217 | 90 / 175 | 73 / 751 |
| Early stop only (prior work) | 92 / 231 | 95 / 82 | 90 / 76 | 72 / 352 |
| Time-out 0.3 s | 92 / 95 | 94 / 53 | 91 / 71 | 70 / 185 |
| **Controller 0.3 s** | **93 / 94** | **93 / 51** | **88 / 54** | **71 / 172** |
| Time-out 0.6 → 0.3 s | 92 / 172 | 95 / 99 | 89 / 129 | 75 / 247 |
| Controller 0.6 → 0.3 s | 91 / 158 | 95 / 71 | 87 / 73 | 71 / 212 |

- **Per move,** the controller uses about 21 J against about 89 J for the original, roughly a quarter.
- **Per episode,** the saving is smaller, because re-planning makes more moves.
- **Controller vs time-out:** within noise. The controller misses the deadline less often on hard PushT (2.6% vs 6.4%).
- **Easy settings:** 2 rounds is enough.
- **Hard settings:** 2 rounds loses 10–25 points, and the deadline planners recover it.

## 5. A new robot: Reacher (`5_cube_reacher/`, figure 5)

The PushT/TwoRoom settings were kept frozen. On Reacher, only the scoring was checked, on seed 41 (closest point 52% vs plan's end 26%). Runs happen in WSL2 with 25 robots at a time to fit in memory; these are the same 50 episodes.

| Planner | Success (sd) | J / episode | J / move |
|---|---|---|---|
| Original LeWM planner | 56% (7) | 115 | 70.5 |
| Controller 0.3 s | 51% (3) | 89 | 12.7 |
| Time-out 0.3 s | 51% (6) | 87 | 13.0 |
| Always 2 rounds | 39% (1) | 48 | 6.2 |

- The controller stays within noise of the original, at 23% less energy per episode and 5.5× less per move.
- "Always 2 rounds" breaks here. The controller avoids that without any tuning.
- Reacher is hard for LeWM itself: about half the episodes, whatever the planner.
- **Cube was not run:** WSL (about 8 GB) runs out of memory, even with 25 robots at a time.

## 6. Battery: a fixed planning budget per episode (`6_battery/`, figure 6)

Each episode gets a fixed total number of rounds (rule 3 in `planner.py`).
- **Even split:** every move gets the same share.
- **Controller:** a move may use up to 2× its fair share, keeping 1 round for every move still to come. Easy moves stop early (5% rule, window 1), which saves rounds for hard ones.

Calibration (PushT harder, seed 41) picked borrow 2 and window 1; details are in `FREEZE.md`. Final test, seeds 42–44, on the harder settings. TwoRoom was never used in calibration.

| Setting | Budget | Even split | Controller | J / episode (even → controller) |
|---|---|---|---|---|
| PushT, harder | 2 rounds / move | 64% | **70%** | 21.7 → 20.5 |
| PushT, harder | 3 rounds / move | 74% | **77%** | 25.5 → 23.9 |
| TwoRoom, harder | 2 rounds / move | 63% | **67%** | 60.5 → 59.5 |
| TwoRoom, harder | 3 rounds / move | 65% | **68%** | 80.2 → 76.4 |

- The controller wins 4 out of 4, by +3 to +6 points, while using slightly less energy.
- Each gain is about the size of the seed spread. The direction is consistent, but the effect is small.
- This is the first test where the controller beats a simple rule.

## 7. Busy GPU (`7_busy_gpu/`, figure 7)

PushT, seeds 42–44. From move 5 on, a second job (`tools/busy_gpu.py`) uses the GPU half the time.

| Planner | Success | Moves later than 0.3 s | Rounds / move |
|---|---|---|---|
| Always 7 rounds | 91% | 100% | 7.0 |
| Time-out 0.3 s | 93% | 3% | 4.8 |
| Controller 0.3 s | 91% | 3% | 4.7 |

- Planners that watch the clock stay on time, with the same success.
- **Caveat:** 7 rounds already takes just over 0.3 s on a free GPU, so this baseline was slightly slow even before the GPU got busy.
- Energy is not compared, because the sensor also counts the second job.

---

## The honest bottom line

1. **Thinking less costs nothing:** same success at a quarter of the energy per move, on PushT, TwoRoom and Reacher.
2. **Closest-point scoring** is what makes re-planning after every move work. It is a change to the official planner; say so wherever it is used.
3. **One frozen rule set carries over** to a robot it was never tuned on (Reacher).
4. **The controller beats simple rules only when there is something to adapt to** (a battery budget). Under a fixed time limit, a plain time-out is just as good. The thesis novelty must come from reading the device state (power mode, temperature) on the Jetson.

## Caveats

- Laptop GPU energy is development-grade. The real claims need the Jetson's power rails.
- Battery and busy-GPU gains are small: within or near the seed spread.
- Reacher runs in WSL2 while PushT and TwoRoom run on Windows, so time per move is not directly comparable across them.
- Folders 0–4 were produced with an earlier version of this code. The planner logic is the same.
