# Results

One folder per experiment. Each run adds one row to the folder's `runs.csv`
(success, time and GPU energy per move). Laptop: RTX 4070, 50 episodes per run.

| Folder | Question | Script | Status |
|---|---|---|---|
| `0_budget_sweep/` | How do success and energy change with planning effort? (16 settings) | earlier scripts | done 2026-11-22 |
| `1_replan_fix/` | Why does re-planning after every move hurt, and does closest-point scoring fix it? | `experiments/1_replan_fix.sh` | done 2026-11-28 |
| `2_effort/` | How many rounds does each move really need? (every round of every move) | `experiments/2_effort.sh` | done 2026-11-28 |
| `3_calibration/` | Controller settings and "hard" settings, chosen on seed 41 only. See `FREEZE.md`. | `experiments/3_calibrate.sh` | done 2026-11-29 |
| `4_final_test/` | 8 planners x 4 settings x seeds 42-44 | `experiments/4_final_test.sh` | done 2026-11-29 |
| `5_cube_reacher/` | Does it hold on a 3-D robot arm (Cube) and Reacher? | `experiments/5_cube_reacher.sh` | Reacher done 2026-11-30; Cube not run (WSL memory) |
| `6_battery/` | Each episode gets a fixed energy budget. Does spending it wisely beat splitting it evenly? | `experiments/6_battery.sh` | done 2026-11-30 |
| `7_busy_gpu/` | The GPU gets busy mid-episode. Does the controller cope better than a time-out? | `experiments/7_busy_gpu.sh` | done 2026-11-30 (PushT) |
| `8_jetson/` | The real numbers: power modes, temperature, energy on the Jetson | to write | planned (Jan 2027) |
| `../RESULTS.md` | All results in one place; `../ROADMAP.md`: what is left | | |
| `figures/`, `videos/` | All plots (`python figures/make_figures.py`), the README animation, 2 videos | | |
| `numbers/` | Every number quoted in the paper (`python tools/make_numbers.py`) | | |
| `scratch/` | Default place for quick test runs | | |

Notes
- Folders 1-4 were produced with an earlier version of this code. The planner logic is the
  same; only the file names differ (e.g. `replan_check.csv` instead of `runs.csv`).
- `0_budget_sweep/` holds the numbers in the thesis proposal (`sweep_success_summary.csv`).
- Energy is GPU-only and laptop-grade. The final claims need the Jetson (folder 8).
- Logs are scrubbed of personal paths with `python tools/scrub_logs.py` (nothing else changes).
