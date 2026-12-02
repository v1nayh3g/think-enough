#!/usr/bin/env bash
# Pick the controller's settings and the "hard" test settings. Calibration seed 41 only.
# The chosen design is written down in results/3_calibration/FREEZE.md BEFORE step 4.
cd "$(dirname "$0")/.." && PY=${PY:-python}
run() { $PY run.py --config-name=$1 policy=${1}_lewm eval.num_eval=50 seed=41 solver=controller \
        plan_config.receding_horizon=1 study.closest_point=true \
        study.csv=results/3_calibration/runs.csv "${@:2}"; }

for task in pusht tworoom; do
  for r in 1 2 3 5 10 30; do run $task solver.good_enough=null solver.n_steps=$r; done   # fixed rounds
  for g in 0.01 0.02 0.05; do run $task solver.good_enough=$g; done                      # rule 1 only
  run $task solver.good_enough=null study.deadline=0.3                                   # rule 2 only
  run $task study.deadline=0.3                                                           # both rules
  run $task study.deadline=0.6 study.deadline_late=0.3 study.late_after=5                # deadline tightens
  # Harder settings: a setting is "hard" if 2 rounds score >= 10 points below 30 rounds
  for hard in "solver.num_samples=64" "solver.num_samples=32 solver.topk=16" \
              "eval.goal_offset_steps=50 eval.eval_budget=100"; do
    for r in 2 30; do run $task solver.good_enough=null solver.n_steps=$r $hard; done
  done
done
