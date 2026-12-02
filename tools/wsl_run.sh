#!/usr/bin/env bash
# Run one experiment inside WSL2 / Linux (Reacher and Cube need MuJoCo).
#   bash tools/wsl_run.sh --config-name=reacher policy=reacher_lewm eval.num_eval=5
# Set STABLEWM_HOME if your checkpoints are elsewhere (e.g. /mnt/c/Users/<you>/.stable-wm).
cd "$(dirname "$0")/.."
export STABLEWM_HOME=${STABLEWM_HOME:-$HOME/.stable-wm} MUJOCO_GL=egl
${PY:-python} run.py "$@"
