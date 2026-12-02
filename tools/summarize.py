"""Average a results folder over seeds:  python tools/summarize.py results/4_final_test

Reads runs.csv in that folder and writes summary.csv next to it, one row per
(setting, planner): success, its spread over seeds, energy and time per move/episode.
"""
import sys
from pathlib import Path

import pandas as pd


def planner_name(r):
    if r.receding == 5:
        return "Original default"
    deadline = "" if pd.isna(r.deadline) else (
        "0.3 s" if pd.isna(r.deadline_late) else "0.6 s -> 0.3 s")
    good_enough = not pd.isna(r.tol)
    if not pd.isna(r.get("battery")):                    # rule 3 runs
        if not good_enough:
            return f"Battery {int(r.battery)}, even split"
        return f"Battery {int(r.battery)}, controller (borrow {int(r.borrow)}, window {int(r.window)})"
    if not deadline:
        return "Early stop" if good_enough else f"Fixed {int(r.iters)} rounds"
    return f"{'Controller' if good_enough else 'Time-out'}, {deadline}"


def setting_name(r):
    task = {"pusht": "PushT", "tworoom": "TwoRoom", "cube": "Cube",
            "reacher": "Reacher"}.get(r.task.replace("_lewm", ""), r.task)
    if r.goal_offset != 25:
        return f"{task}, goal {int(r.goal_offset)} steps"
    if r.samples != 300:
        return f"{task}, {int(r.samples)} candidates"
    return task


def summarize(folder):
    runs = pd.read_csv(Path(folder) / "runs.csv")
    runs["planner"] = runs.apply(planner_name, axis=1)
    runs["setting"] = runs.apply(setting_name, axis=1)
    runs["J_episode"] = runs.J_per_decision * runs.decisions / runs.episodes
    s = runs.groupby(["setting", "planner"]).agg(
        seeds=("seed", "nunique"), success=("success", "mean"), success_sd=("success", "std"),
        J_episode=("J_episode", "mean"), J_decision=("J_per_decision", "mean"),
        sec_decision=("sec_per_decision", "mean"), rounds=("rounds_mean", "mean"),
        miss_pct=("miss_pct", "mean")).reset_index().round(2)
    s.to_csv(Path(folder) / "summary.csv", index=False)
    print(s.to_string(index=False))


if __name__ == "__main__":
    summarize(sys.argv[1])
