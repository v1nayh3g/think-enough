#!/usr/bin/env bash
# Python setup inside WSL2 / Linux for Cube and Reacher (~6 GB download). Run once:
#   bash tools/wsl_setup.sh
# Versions match the Windows environment used for PushT and TwoRoom.
set -e
sudo apt-get update && sudo apt-get install -y libegl1 libgl1 libglew-dev wget
wget -q https://github.com/conda-forge/miniforge/releases/latest/download/Miniforge3-Linux-x86_64.sh -O /tmp/mf.sh
bash /tmp/mf.sh -b -p "$HOME/miniforge3"
"$HOME/miniforge3/bin/conda" create -y -n lewm python=3.10
PIP="$HOME/miniforge3/envs/lewm/bin/pip"
$PIP install torch==2.6.0 torchvision==0.21.0 --index-url https://download.pytorch.org/whl/cu124
$PIP install stable-worldmodel==0.1.1 stable-pretraining==0.1.8 transformers==5.20.2 zeus==0.17.0 \
     hydra-core==1.3.8 mujoco==3.17.0 dm_control==1.0.50 ogbench==1.2.2 gymnasium==1.4.0 \
     gymnasium-robotics==1.4.2 pandas==2.3.3 matplotlib==3.10.9 imageio-ffmpeg==0.8.1 scikit-learn==1.7.2
echo "Done. Python: $HOME/miniforge3/envs/lewm/bin/python"
