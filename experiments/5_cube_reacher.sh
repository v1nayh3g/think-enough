#!/usr/bin/env bash
# Does it hold on a 3-D robot arm (Cube) and on Reacher? Runs inside WSL2 (MuJoCo).
#   bash experiments/5_cube_reacher.sh calibrate        # seed 41 only
#   bash experiments/5_cube_reacher.sh freeze           # applies the rule below -> FREEZE.md
#   bash experiments/5_cube_reacher.sh final            # seeds 42-44
# 50 robots at once need more memory than WSL has (~8 GB): run them 25 at a time
# (study.group=25; same 50 episodes).
#
# Freeze rule (written before calibrating):
#   Re-planning planners use closest-point scoring, unless scoring the plan's end
#   gives >= 10 points more success with 30 rounds on seed 41. Then use the end.
#   Deadline stays 0.3 s and good-enough 5% over 3 rounds, as frozen for PushT/TwoRoom.
cd "$(dirname "$0")/.."
PY=${PY:-$HOME/miniforge3/envs/lewm/bin/python}
export STABLEWM_HOME=${STABLEWM_HOME:-$HOME/.stable-wm} MUJOCO_GL=egl
OUT=results/5_cube_reacher

TASKS=${TASKS:-reacher cube}
base()   { local g=study.group=25   # 25 robots at a time: WSL has ~8 GB
           $PY run.py --config-name=$1 policy=$1_lewm eval.num_eval=50 seed=$2 study.csv=$3 $g "${@:4}"; }
replan() { base "$@" solver=controller plan_config.receding_horizon=1; }

if [ "$1" = calibrate ]; then
  for task in $TASKS; do
    C=$OUT/calibration.csv
    base   $task 41 $C                                                              # original
    replan $task 41 $C study.closest_point=true  solver.good_enough=null            # 30 rounds, closest point
    replan $task 41 $C study.closest_point=false solver.good_enough=null            # 30 rounds, end of plan
    replan $task 41 $C study.closest_point=true  solver.good_enough=null solver.n_steps=2   # 2 rounds
    replan $task 41 $C study.closest_point=true  study.deadline=0.3                 # controller
  done
fi

if [ "$1" = freeze ]; then
  $PY - <<'PYEOF'
import pandas as pd, datetime
c = pd.read_csv("results/5_cube_reacher/calibration.csv")
c = c[(c.receding == 1) & (c.iters == 30) & c.tol.isna()]
lines = [f"# Scoring frozen {datetime.datetime.now():%Y-%m-%d %H:%M}, from seed 41 only",
         "", "Rule (written before calibrating): closest-point scoring unless scoring the plan's",
         "end gives >= 10 points more success with 30 rounds. Then use the end.", "",
         "| Task | closest point | plan's end | Use |", "|---|---|---|---|"]
for task, d in c.groupby("task"):
    cp = d[d.cost_any_step].success.iloc[-1]; end = d[~d.cost_any_step].success.iloc[-1]
    use = "end" if end >= cp + 10 else "closest"
    lines.append(f"| {task.replace('_lewm', '')} | {cp:.0f}% | {end:.0f}% | {use} |")
    open(f"results/5_cube_reacher/SCORE_{task.replace('_lewm', '')}", "w").write(
        "false" if use == "end" else "true")
text = "\n".join(lines) + "\n"
open("results/5_cube_reacher/FREEZE.md", "w").write(text)
print(text)
PYEOF
fi

if [ "$1" = final ]; then
  for seed in 42 43 44; do
    for task in $TASKS; do
      S="study.closest_point=$(cat $OUT/SCORE_$task)"
      F=$OUT/runs.csv
      base   $task $seed $F                                                   # 1 original
      replan $task $seed $F $S solver.good_enough=null solver.n_steps=2       # 2 always 2 rounds
      replan $task $seed $F $S solver.good_enough=null study.deadline=0.3     # 5 time-out 0.3 s
      replan $task $seed $F $S study.deadline=0.3                             # 6 CONTROLLER 0.3 s
    done
  done
fi
