"""Measuring: how long each planning call takes and how much GPU energy it uses.

Meter wraps the planner without changing what it computes. Optionally it also
saves every planning round of every move (to see how the plan improves).
Energy comes from the GPU's own sensor (NVML, read through Zeus).
"""
import atexit
import json
import subprocess
import sys
import time
from pathlib import Path

import torch
from stable_worldmodel.solver.callbacks import Callback
from zeus.monitor import ZeusMonitor


class RoundLog(Callback):
    """Official callback hook: called after every planning round."""
    name = "rounds"

    def compute(self, costs, topk_vals, **_):
        return dict(best=costs.min(dim=1).values.tolist(),        # best plan's cost
                    elite_mean=topk_vals.mean(dim=1).tolist(),    # average of the kept 30
                    elite_std=topk_vals.std(dim=1).tolist())      # do the kept plans agree?


class Meter:
    def __init__(self, planner, rounds_log=None, busy_after=None, busy_share=0.5):
        self.planner, self.calls, self.rounds_log = planner, [], rounds_log
        self.busy_after, self.busy_share = busy_after, busy_share   # busy-GPU test
        self.gpu = ZeusMonitor(gpu_indices=[0], cpu_indices=[], approx_instant_energy=True)
        if rounds_log:
            planner.callbacks.append(RoundLog(reduction="none"))

    def __getattr__(self, name):            # otherwise behave like the planner
        return getattr(self.planner, name)

    def __call__(self, *args, **kwargs):
        return self.solve(*args, **kwargs)

    def solve(self, info_dict, init_action=None):
        n_moves = len(next(iter(info_dict.values())))   # one move per robot being planned
        tag = f"call_{len(self.calls)}"
        if self.busy_after is not None and len(self.calls) == self.busy_after:
            self.make_gpu_busy()
        torch.cuda.synchronize()
        self.gpu.begin_window(tag, sync_execution=True)
        t0 = time.perf_counter()
        out = self.planner.solve(info_dict, init_action)
        torch.cuda.synchronize()
        sec = time.perf_counter() - t0
        joules = self.gpu.end_window(tag, sync_execution=True).total_energy
        self.calls.append(dict(moves=n_moves, sec=sec, J=joules))
        if self.rounds_log:
            self.save_rounds(out["callbacks"]["rounds"], sec / n_moves, joules / n_moves)
        return out

    def make_gpu_busy(self):
        """Start a second GPU job (tools/busy_gpu.py) and wait until it is running."""
        script = Path(__file__).parent / "tools" / "busy_gpu.py"
        job = subprocess.Popen([sys.executable, str(script), str(self.busy_share)],
                               stdout=subprocess.PIPE, text=True)
        job.stdout.readline()                            # it prints "busy" once running
        atexit.register(job.kill)

    def save_rounds(self, history, sec, joules):
        """One JSON line per move: the cost after each round, plus its time and energy."""
        path = Path(self.rounds_log)
        path.parent.mkdir(parents=True, exist_ok=True)
        with path.open("a") as f:
            for move in history:                         # batch_size=1: one batch = one move
                f.write(json.dumps(dict(
                    best=[r["best"][0] for r in move],
                    elite_mean=[r["elite_mean"][0] for r in move],
                    elite_std=[r["elite_std"][0] for r in move],
                    sec=sec, J=joules)) + "\n")

    def summary(self):
        moves = sum(c["moves"] for c in self.calls)
        return dict(decisions=moves,
                    sec_per_decision=sum(c["sec"] for c in self.calls) / moves,
                    J_per_decision=sum(c["J"] for c in self.calls) / moves)
