#!/usr/bin/env bash
# Battery: each episode gets a fixed number of planning rounds in total (energy ~ rounds).
# Question: does spending it wisely (stop early on easy moves, spend more on hard ones)
# beat splitting it evenly over the moves?
#   bash experiments/6_battery.sh calibrate             # seed 41, PushT hard setting only
#   (write results/6_battery/FREEZE.md using the rule below)
#   BORROW=2 WINDOW=1 bash experiments/6_battery.sh final
#
# Freeze rule (written before calibrating):
#   Pick the (borrow, window) with the highest success averaged over both batteries
#   on seed 41. Ties (within 2 points): pick the one using less energy.
#   The final test then uses it unchanged on PushT AND on TwoRoom (never calibrated there).
cd "$(dirname "$0")/.."
PY=${PY:-python}
OUT=results/6_battery

# re-plan every move, closest-point scoring, no deadline (as in the final test)
run() { $PY run.py --config-name=$1 policy=$1_lewm eval.num_eval=50 seed=$2 study.csv=$3 \
          solver=controller plan_config.receding_horizon=1 study.closest_point=true "${@:4}"; }
even()  { run "$@" solver.good_enough=null; }                 # even split: fair share every move

PUSHT_HARD="solver.num_samples=64 solver.topk=30"             # hard settings from 3_calibration
TWOROOM_HARD="eval.goal_offset_steps=50 eval.eval_budget=100"

if [ "$1" = calibrate ]; then
  C=$OUT/calibration.csv
  for b in 20 30; do                                          # 10 moves: 2 or 3 rounds per move
    even pusht 41 $C $PUSHT_HARD study.battery=$b
    for borrow in 1 2; do for w in 1 3; do
      run pusht 41 $C $PUSHT_HARD study.battery=$b solver.borrow=$borrow solver.window=$w
    done; done
  done
fi

if [ "$1" = final ]; then
  K="solver.borrow=${BORROW:?} solver.window=${WINDOW:?}"
  F=$OUT/runs.csv
  for seed in 42 43 44; do
    for b in 20 30; do                                        # PushT: 10 moves per episode
      even pusht $seed $F $PUSHT_HARD study.battery=$b
      run  pusht $seed $F $PUSHT_HARD study.battery=$b $K
    done
    for b in 40 60; do                                        # TwoRoom: 20 moves per episode
      even tworoom $seed $F $TWOROOM_HARD study.battery=$b
      run  tworoom $seed $F $TWOROOM_HARD study.battery=$b $K
    done
  done
fi
