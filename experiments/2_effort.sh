#!/usr/bin/env bash
# How many planning rounds does each move really need? Saves every round of every move.
# Calibration seed 41 only.
cd "$(dirname "$0")/.." && PY=${PY:-python}
OUT=results/2_effort
for task in pusht tworoom; do
  $PY run.py --config-name=$task policy=${task}_lewm eval.num_eval=50 seed=41 \
      plan_config.receding_horizon=1 study.closest_point=true \
      study.csv=$OUT/runs.csv study.rounds_log=$OUT/${task}_rounds.jsonl
done
