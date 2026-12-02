#!/usr/bin/env bash
# Why did re-planning after every move HURT? And does closest-point scoring fix it?
# Calibration seed 41 only. Default planner (300 plans x 30 rounds x 5 blocks ahead).
cd "$(dirname "$0")/.." && PY=${PY:-python}
run() { $PY run.py eval.num_eval=50 seed=41 study.csv=results/1_replan_fix/runs.csv "$@"; }

for task in pusht tworoom; do
  P="--config-name=$task policy=${task}_lewm"
  run $P plan_config.receding_horizon=5                            # original: re-plan every 5 blocks
  run $P plan_config.receding_horizon=1                            # re-plan every block
  run $P plan_config.receding_horizon=1 study.closest_point=true   # ... with the fix
done
# Ruled out on PushT: turning off warm start (20%), looking ahead only 3 blocks (56%)
run --config-name=pusht policy=pusht_lewm plan_config.receding_horizon=1 +plan_config.warm_start=false
run --config-name=pusht policy=pusht_lewm plan_config.receding_horizon=1 plan_config.horizon=3
