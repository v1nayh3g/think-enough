# Roadmap

What is done, and what comes next. Each item becomes one folder in `results/` and one section
in `RESULTS.md` (see `.claude/skills/add-experiment/SKILL.md`).

## Done (v0.1, December 2026, laptop RTX 4070)

- [x] **0. Budget sweep:** more planning is not always better (16 settings).
- [x] **1. The fix:** closest-point scoring makes re-planning every move work.
- [x] **2. Effort per move:** every round of every move logged; effort varies a lot.
- [x] **3–4. Final test:** 8 planners × PushT and TwoRoom (normal and harder) × seeds 42–44.
- [x] **5. Reacher:** a robot the controller was never tuned on.
- [x] **6. Battery:** a fixed planning budget per episode.
- [x] **7. Busy GPU:** a second job slows the GPU mid-episode (PushT).

## Next

- [ ] **Cube** (3-D arm). Needs about 12 GB of memory for the evaluation; then
      `TASKS=cube bash experiments/5_cube_reacher.sh calibrate`, `freeze`, `final`.
- [ ] **The other 4 planners on Reacher and Cube** (always 30 rounds, early stop, and the two
      "deadline tightens" planners), copied from `experiments/planners.sh`.
- [ ] **Busy GPU, fairer and wider:** a fixed-rounds baseline that fits the deadline on a free
      GPU (about 5 rounds), and TwoRoom as well as PushT.
- [ ] **NVIDIA Jetson (early 2027):** on-board energy, power modes and temperature
      (`results/8_jetson/`). The controller reads the device's state as well as the plan's
      progress. This is the main test of the thesis.

## Known limits

- Energy so far is laptop GPU-only. Final claims need the Jetson's power rails.
- Under a fixed deadline, the controller ties with a plain time-out.
- The battery and busy-GPU gains are small, about the size of the seed spread.
- On Reacher, the original planner (56%) is slightly ahead of re-planning every move (51%), within noise.
