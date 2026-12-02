"""Write every number quoted in the paper and slides, straight from results/.

    python tools/make_numbers.py              ->  results/numbers/numbers.tex  and  data/*.csv
    python tools/make_numbers.py ../proposal  ->  write them next to a LaTeX paper instead

A paper or slide deck can \\input{numbers.tex}, so no number is ever typed by hand.
"""
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent.parent
R = HERE / "results"
OUT = Path(sys.argv[1]) if len(sys.argv) > 1 else R / "numbers"
(OUT / "data").mkdir(parents=True, exist_ok=True)
sys.path.insert(0, str(HERE / "figures"))
from make_figures import rounds_needed  # noqa: E402

macros = {}


def put(name, value, fmt="{:.0f}"):
    macros[name] = fmt.format(value)


def pick(df, **kw):
    for k, v in kw.items():
        df = df[df[k] == v]
    return df.iloc[0]


# 0. budget sweep (PushT, original planner)
s = pd.read_csv(R / "0_budget_sweep/sweep_success_summary.csv")
for name, (n, i, h) in {"Def": (300, 30, 5), "Half": (300, 30, 3),
                        "Far": (300, 30, 8), "Floor": (16, 3, 5)}.items():
    r = pick(s, samples=n, iters=i, horizon=h)
    put(name + "Succ", r.success)
    put(name + "J", r.energy)
put("DefLat", pick(s, samples=300, iters=30, horizon=5).lat / 1000, "{:.1f}")
s[["energy", "success"]].to_csv(OUT / "data/sweep.csv", index=False)

# 1. the fix (seed 41): original every 5 blocks / every move / every move + closest point
pt = pd.read_csv(R / "1_replan_fix/replan_check.csv")
fx = pd.read_csv(R / "1_replan_fix/replan_fix.csv")
tr = pd.read_csv(R / "1_replan_fix/tworoom_replan_and_rounds.csv")
rc = pd.read_csv(R / "5_cube_reacher/calibration.csv")
fix = {"PushT": [pt.success[0], pt.success[1], fx.success[1]],
       "TwoRoom": list(tr.success[:3]),
       "Reacher": [rc.success[0], rc[(rc.receding == 1) & (rc.iters == 30) & ~rc.cost_any_step.astype(bool)].success.iloc[0],
                   rc.success[1]]}
for task, (a, b, c) in fix.items():
    put(f"Fix{task}Orig", a); put(f"Fix{task}Every", b); put(f"Fix{task}Closest", c)
pd.DataFrame([[t, *v] for t, v in fix.items()],
             columns=["task", "orig", "every", "closest"]).to_csv(OUT / "data/fix.csv", index=False)

# 2. effort per move (seed 41)
for task in ["pusht", "tworoom"]:
    need = np.array([rounds_needed(json.loads(l)["elite_mean"])
                     for l in open(R / f"2_effort/{task}_rounds.jsonl")])
    put(f"Need{task.capitalize()}Median", np.median(need))
    put(f"Need{task.capitalize()}Min", need.min())
    put(f"Need{task.capitalize()}Max", need.max())

# 4. final test (seeds 42-44)
f = pd.read_csv(R / "4_final_test/summary.csv")
settings = ["PushT", "TwoRoom", "PushT, 64 candidates", "TwoRoom, goal 50 steps"]
rows = [("Original LeWM planner", "Original default"), ("Always 2 rounds", "Fixed 2 rounds"),
        ("Always 30 rounds", "Fixed 30 rounds"), ("Early stop only", "Early stop"),
        ("Time-out 0.3\\,s", "Time-out, 0.3 s"), ("\\textbf{Controller 0.3\\,s}", "Controller, 0.3 s")]
lines = []
for label, planner in rows:
    cells = [f"{pick(f, setting=st, planner=planner).success:.0f} / {pick(f, setting=st, planner=planner).J_episode:.0f}"
             for st in settings]
    lines.append(label + " & " + " & ".join(cells) + r" \\")
macros["FinalRows"] = "\n".join(lines)
o, c = pick(f, setting="PushT", planner="Original default"), pick(f, setting="PushT", planner="Controller, 0.3 s")
put("FinalPushtOrigSucc", o.success); put("FinalPushtCtrlSucc", c.success)
put("FinalPushtOrigJmove", o.J_decision); put("FinalPushtCtrlJmove", c.J_decision)
put("FinalPushtOrigJep", o.J_episode); put("FinalPushtCtrlJep", c.J_episode)
o, c = pick(f, setting="TwoRoom", planner="Original default"), pick(f, setting="TwoRoom", planner="Controller, 0.3 s")
put("FinalTwoOrigSucc", o.success); put("FinalTwoCtrlSucc", c.success)
put("FinalTwoOrigJep", o.J_episode); put("FinalTwoCtrlJep", c.J_episode)

# 5. Reacher
rr = pd.read_csv(R / "5_cube_reacher/summary.csv")
for key, planner in {"Orig": "Original default", "Ctrl": "Controller, 0.3 s",
                     "Two": "Fixed 2 rounds", "Tout": "Time-out, 0.3 s"}.items():
    r = pick(rr, planner=planner)
    put(f"Reach{key}Succ", r.success); put(f"Reach{key}Jep", r.J_episode); put(f"Reach{key}Jmove", r.J_decision)

# 6. battery
b = pd.read_csv(R / "6_battery/summary.csv")
b["task"] = b.setting.str.split(",").str[0]
b["budget"] = b.planner.str.extract(r"Battery (\d+)").astype(int)
b["who"] = np.where(b.planner.str.contains("even"), "even", "ctrl")
bt = b.pivot_table(index=["task", "budget"], columns="who", values=["success", "J_episode"]).reset_index()
bt.columns = ["task", "budget", "J_ctrl", "J_even", "succ_ctrl", "succ_even"]
bt["per_move"] = bt.groupby("task").budget.rank().astype(int) + 1     # 2 or 3 rounds per move
bt["label"] = bt.task + " " + bt.per_move.astype(str) + " rounds per move"
bt.to_csv(OUT / "data/battery.csv", index=False)
gain = bt.succ_ctrl - bt.succ_even
put("BatWins", (gain > 0).sum()); put("BatN", len(bt))
put("BatGainMin", gain.min()); put("BatGainMax", gain.max())

# 7. busy GPU
g = pd.read_csv(R / "7_busy_gpu/summary.csv")
for key, planner in {"Fixed": "Fixed 7 rounds", "Tout": "Time-out, 0.3 s", "Ctrl": "Controller, 0.3 s"}.items():
    r = pick(g, planner=planner)
    put(f"Busy{key}Succ", r.success); put(f"Busy{key}Miss", r.miss_pct)
put("BusyFixedSec", pick(g, planner="Fixed 7 rounds").sec_decision, "{:.2f}")

(OUT / "numbers.tex").write_text(
    "% generated by tools/make_numbers.py -- do not edit\n"
    + "".join(f"\\newcommand{{\\{k}}}{{{v}}}\n" for k, v in macros.items()), encoding="utf-8")
print((OUT / "numbers.tex").read_text(encoding="utf-8"))
