#!/usr/bin/env bash
# FINAL TEST on seeds 42-44 (never used while designing). 8 planners x 4 settings x 3 seeds.
cd "$(dirname "$0")/.." && source experiments/planners.sh
CSV=results/4_final_test/runs.csv
for seed in 42 43 44; do
  planners pusht   $seed $CSV
  planners tworoom $seed $CSV
  planners pusht   $seed $CSV solver.num_samples=64                              # hard PushT
  planners tworoom $seed $CSV eval.goal_offset_steps=50 eval.eval_budget=100     # hard TwoRoom
done
