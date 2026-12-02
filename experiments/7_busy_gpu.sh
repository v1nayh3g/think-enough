#!/usr/bin/env bash
# Busy GPU: from planning call 5 on, a second job uses the GPU half the time,
# so every planning round gets slower. Target: 0.3 s per move.
# Compared: fixed 7 rounds (about 0.3 s on a free GPU), time-out 0.3 s, controller 0.3 s.
# Measured: success and % of moves over 0.3 s. (Energy is not compared here:
# the GPU sensor also counts the second job.)
#   bash experiments/7_busy_gpu.sh
cd "$(dirname "$0")/.."
PY=${PY:-python}
F=results/7_busy_gpu/runs.csv
BUSY="study.busy_after=5 study.busy_share=0.5"
run() { $PY run.py --config-name=pusht policy=pusht_lewm eval.num_eval=50 seed=$1 study.csv=$F \
          solver=controller plan_config.receding_horizon=1 study.closest_point=true $BUSY "${@:2}"; }
for seed in 42 43 44; do
  run $seed solver.good_enough=null solver.n_steps=7 study.target_sec=0.3   # fixed 7 rounds
  run $seed solver.good_enough=null study.deadline=0.3                      # time-out 0.3 s
  run $seed study.deadline=0.3                                              # CONTROLLER 0.3 s
done
