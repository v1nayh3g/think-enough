# The 8 planners compared in the final tests (sourced by 4_final_test.sh and 5_cube_reacher.sh).
# Usage: planners TASK SEED CSV [extra settings...]
PY=${PY:-python}
planners() {
  local task=$1 seed=$2 csv=$3; shift 3
  local B="$PY run.py --config-name=$task policy=${task}_lewm eval.num_eval=50 seed=$seed study.csv=$csv"
  local R="$B solver=controller plan_config.receding_horizon=1 study.closest_point=true"
  local TIGHTENS="study.deadline=0.6 study.deadline_late=0.3 study.late_after=5"
  $B "$@"                                                     # 1 original LeWM planner
  $R solver.good_enough=null solver.n_steps=2 "$@"            # 2 always 2 rounds
  $R solver.good_enough=null "$@"                             # 3 always 30 rounds
  $R "$@"                                                     # 4 stop when good enough (prior work)
  $R solver.good_enough=null study.deadline=0.3 "$@"          # 5 time-out 0.3 s
  $R study.deadline=0.3 "$@"                                  # 6 CONTROLLER 0.3 s
  $R solver.good_enough=null $TIGHTENS "$@"                   # 7 time-out, deadline tightens
  $R $TIGHTENS "$@"                                           # 8 CONTROLLER, deadline tightens
}
