"""The README animation: 16 real planning moves, filled round by round.

Each row is one logged PushT move (16 picked evenly across all 192) (results/2_effort/pusht_rounds.jsonl: the cost after
every one of its 30 rounds). Blue cells are the rounds the controller's "good enough"
rule would use on that move (replayed on the log: stop once the plan improves by less
than 5% over 3 rounds). Grey cells are what the original planner spends anyway.

Run:  python figures/make_hero.py   ->  results/figures/hero.gif (+ hero.png, last frame)
"""
import io
import json

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from matplotlib.patches import FancyBboxPatch
from PIL import Image

from style import BLUE, GRID, INK, INK2, MUTED, OUT, RESULTS, SURF

N_MOVES, ROUNDS, TOL, WINDOW = 16, 30, 0.05, 3


def stop_round(curve):
    """Rule 1 of planner.Controller, replayed on one logged move."""
    for k in range(WINDOW + 1, len(curve) + 1):
        old, new = curve[k - 1 - WINDOW], curve[k - 1]
        if (old - new) / max(abs(old), 1e-8) < TOL:
            return k
    return len(curve)


moves = [json.loads(l) for l in open(RESULTS / "2_effort/pusht_rounds.jsonl")]
all_stops = np.array([stop_round(m["elite_mean"]) for m in moves])
# 16 moves spread evenly over the whole log (by stop round), shown in a fixed shuffled order,
# so the picture has the same mix of easy and hard moves as all 192.
ranked = np.argsort(all_stops, kind="stable")
pick = ranked[np.linspace(0, len(ranked) - 1, N_MOVES).round().astype(int)]
stops = all_stops[np.random.default_rng(0).permutation(pick)]

f = pd.read_csv(RESULTS / "4_final_test/summary.csv").set_index(["setting", "planner"])
j_orig = f.loc[("PushT", "Original default"), "J_decision"]
j_ctrl = f.loc[("PushT", "Controller, 0.3 s"), "J_decision"]


def frame(t, final=False):
    fig = plt.figure(figsize=(11, 6.2), dpi=100)
    fig.text(0.04, 0.94, "Every move gets 30 planning rounds. Most don't need them.",
             fontsize=19, weight="bold", color=INK, va="top")
    fig.text(0.04, 0.885, f"{N_MOVES} real PushT moves, one per row. Blue: rounds until the plan stopped "
             "improving.\nGrey: rounds the original planner spends anyway.",
             fontsize=11.5, color=INK2, va="top", linespacing=1.4)
    ax = fig.add_axes([0.04, 0.12, 0.62, 0.68])
    ax.set_xlim(0, ROUNDS)
    ax.set_ylim(N_MOVES, 0)
    ax.axis("off")
    for i, s in enumerate(stops):
        for k in range(1, min(t, ROUNDS) + 1):
            used = k <= s
            ax.add_patch(FancyBboxPatch((k - 1 + 0.08, i + 0.14), 0.84, 0.72,
                                        boxstyle="round,pad=0,rounding_size=0.15",
                                        color=BLUE if used else GRID, lw=0))
        if t >= s:
            ax.text(s - 0.5, i + 0.5, "✓", ha="center", va="center", color=SURF,
                    fontsize=9, weight="bold")
    for k in (1, 10, 20, 30):
        ax.text(k - 0.5, N_MOVES + 0.55, str(k), ha="center", va="top", fontsize=10, color=MUTED)
    ax.text(ROUNDS / 2, N_MOVES + 1.35, "planning round", ha="center", va="top",
            fontsize=10.5, color=INK2)

    orig = N_MOVES * min(t, ROUNDS)
    ctrl = int(np.minimum(stops, t).sum())
    x = 0.71
    fig.text(x, 0.78, "rounds spent so far", fontsize=11, color=INK2)
    fig.text(x, 0.70, "original planner", fontsize=12, color=INK2)
    fig.text(x, 0.62, f"{orig}", fontsize=34, weight="bold", color=MUTED)
    fig.text(x, 0.50, "stop when good enough", fontsize=12, color=INK2)
    fig.text(x, 0.42, f"{ctrl}", fontsize=34, weight="bold", color=BLUE)
    if final:
        saved = 100 * (1 - all_stops.sum() / (len(all_stops) * ROUNDS))
        fig.text(x, 0.29, f"{saved:.0f}% fewer rounds\nover all {len(all_stops)} logged moves",
                 fontsize=13.5, weight="bold", color=INK, va="top", linespacing=1.3)
        fig.text(x, 0.16, f"Adding a 0.3 s deadline: {j_orig:.0f} J → {j_ctrl:.0f} J\n"
                 "per move, same success (final test).", fontsize=10.5, color=INK2,
                 va="top", linespacing=1.4)
    fig.text(0.04, 0.025, "Logged on seed 41, re-planning every move with closest-point "
             "scoring. Rule replayed on the log: < 5% better over 3 rounds → stop.",
             fontsize=9, color=MUTED)
    buf = io.BytesIO()
    fig.savefig(buf, format="png", facecolor=SURF)
    plt.close(fig)
    buf.seek(0)
    return Image.open(buf).convert("RGB")


if __name__ == "__main__":
    frames = [frame(t) for t in range(0, ROUNDS + 1)] + [frame(ROUNDS, final=True)]
    durations = [700] + [140] * (ROUNDS - 1) + [600, 5000]
    pal = frames[-1].quantize(colors=64, method=Image.Quantize.MEDIANCUT)
    gif = [fr.quantize(palette=pal, dither=Image.Dither.NONE) for fr in frames]
    gif[0].save(OUT / "hero.gif", save_all=True, append_images=gif[1:],
                duration=durations, loop=0, optimize=True)
    frames[-1].save(OUT / "hero.png")
    print("wrote", OUT / "hero.gif", f"({(OUT / 'hero.gif').stat().st_size / 1e6:.1f} MB)")
