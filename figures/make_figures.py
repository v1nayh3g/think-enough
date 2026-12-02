"""The story in five figures, made from saved results (no experiments are run).

  0_more_is_not_better   planning effort vs success and energy (16 settings)
  1_the_fix              re-planning after every move fails with the original scoring; the fix
  2_effort_varies        how many planning rounds each move really needed
  3_success_vs_energy    every planner on every setting (final test)
  4_headline             original planner vs the controller

Run:  python figures/make_figures.py   ->  results/figures/  (PNG + PDF)
"""
import json

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

from style import AQUA, BLUE, GRID, INK, INK2, MUTED, ORANGE, RESULTS, SURF, headline, save


# ------------------------------------------------- 0. more is not better
def fig_budget():
    d = pd.read_csv(RESULTS / "0_budget_sweep/sweep_success_summary.csv")
    d["name"] = d.samples.astype(str) + "×" + d.iters.astype(str) + "×" + d.horizon.astype(str)
    fig, ax = plt.subplots(figsize=(11, 5.6))
    ax.errorbar(d.energy, d.success, yerr=d.success_sd, fmt="none", ecolor=MUTED,
                elinewidth=1, alpha=0.6)
    ax.scatter(d.energy, d.success, s=55, color=MUTED, edgecolor=SURF, linewidth=1.5, zorder=3)
    best = d.sort_values("energy").success.cummax()          # best success at or below each cost
    ax.step(d.sort_values("energy").energy, best, where="post", color=BLUE, lw=2, zorder=2)
    notes = {"300×30×5": ("Original setting\n89% at 94 J", (10, -32), INK),
             "300×30×3": ("Same success,\nhalf the energy", (-12, 22), BLUE),
             "300×30×8": ("Look further ahead:\nworse AND costlier", (-10, -38), ORANGE),
             "64×3×5": ("Too little:\nalmost always fails", (14, 28), ORANGE)}
    for name, (text, off, c) in notes.items():
        r = d[d.name == name].iloc[0]
        ax.scatter(r.energy, r.success, s=110, color=c, edgecolor=SURF, linewidth=2, zorder=4)
        ax.annotate(text, (r.energy, r.success), xytext=off, textcoords="offset points",
                    ha="right" if off[0] < 0 else "left", fontsize=10, color=c, weight="bold",
                    arrowprops=dict(arrowstyle="-", color=c, lw=1))
    ax.set_xscale("log")
    ax.set_xticks([2, 5, 10, 20, 50, 100, 200], ["2", "5", "10", "20", "50", "100", "200"])
    ax.minorticks_off()
    ax.set_xlabel("GPU energy per decision (J, log scale)")
    ax.set_ylabel("episodes solved (%)")
    ax.set_ylim(0, 100)
    headline(fig, "More planning is not always better",
             "16 planner settings on PushT (candidates × rounds × blocks ahead). Blue line = best "
             "success reachable for each energy.",
             "PushT, 3 seeds × 50 episodes per setting, re-plan every 5 blocks (original).")
    fig.subplots_adjust(left=0.08, right=0.97, top=0.82, bottom=0.13)
    save(fig, "0_more_is_not_better")


# ---------------------------------------------------------------- 1. the fix
def fig_fix():
    pusht = pd.read_csv(RESULTS / "1_replan_fix/replan_check.csv").iloc[[0, 1]]
    fix = pd.read_csv(RESULTS / "1_replan_fix/replan_fix.csv").iloc[[1]]
    tr = pd.read_csv(RESULTS / "1_replan_fix/tworoom_replan_and_rounds.csv").iloc[[0, 1, 2]]
    rows = {"PushT": [pusht.success.iloc[0], pusht.success.iloc[1], fix.success.iloc[0]],
            "TwoRoom": list(tr.success)}
    labels = ["Re-plan every 5 blocks\n(original)", "Re-plan every block\n(original scoring)",
              "Re-plan every block\n(score closest point)"]
    colors = [MUTED, MUTED, BLUE]

    fig, axes = plt.subplots(1, 2, figsize=(11, 4.6), sharey=True)
    for ax, (task, vals) in zip(axes, rows.items()):
        y = np.arange(3)[::-1]
        ax.barh(y, vals, color=colors, height=0.62, edgecolor=SURF, linewidth=2)
        for yi, v in zip(y, vals):
            ax.text(v + 1.5, yi, f"{v:.0f}%", va="center", fontsize=12, weight="bold",
                    color=BLUE if v == vals[2] else INK2)
        ax.set_yticks(y, labels)
        ax.set_xlim(0, 112)
        ax.set_xticks([0, 25, 50, 75, 100], ["0", "25", "50", "75", "100%"])
        ax.set_title(task)
        ax.grid(axis="y", visible=False)
    axes[0].set_xlabel("episodes solved")
    axes[1].set_xlabel("episodes solved")
    headline(fig, "One small change makes re-planning work",
          "The original planner only checks where a plan ENDS. Checking its closest point to the goal "
          "lets the robot re-plan after every move.")
    fig.text(0.02, 0.01, "Calibration seed 41, 50 episodes per bar, default planner 300×30×5.",
             fontsize=9, color=MUTED)
    fig.subplots_adjust(left=0.2, right=0.97, top=0.76, bottom=0.17, wspace=0.08)
    save(fig, "1_the_fix")


# ------------------------------------------------------- 2. effort varies
def rounds_needed(curve, frac=0.95):
    c = np.asarray(curve)
    gain = c[0] - c.min()
    return 1 if gain <= 0 else int(np.argmax(c[0] - c >= frac * gain)) + 1


def fig_effort():
    files = {"PushT": RESULTS / "2_effort/pusht_rounds.jsonl",
             "TwoRoom": RESULTS / "2_effort/tworoom_rounds.jsonl"}
    fig, axes = plt.subplots(1, 2, figsize=(11, 4.6), sharey=False)
    for ax, (task, f) in zip(axes, files.items()):
        need = np.array([rounds_needed(json.loads(l)["elite_mean"]) for l in open(f)])
        ax.hist(need, bins=np.arange(0.5, 31.5, 1), color=BLUE, edgecolor=SURF, linewidth=1.5)
        ax.axvline(30, color=INK2, lw=1.5, ls=(0, (3, 3)))
        ax.text(29.4, ax.get_ylim()[1] * 0.93, "the planner\nalways uses 30",
                ha="right", va="top", fontsize=10, color=INK2)
        med = np.median(need)
        ax.text(0.03, 0.95, f"{len(need)} moves\nmedian {med:.0f} rounds\n"
                f"{np.mean(need <= 10) * 100:.0f}% need 10 or fewer",
                transform=ax.transAxes, va="top", fontsize=10.5, color=INK)
        ax.set_title(task)
        ax.set_xlabel("planning rounds the move really needed")
        ax.set_xlim(0, 31)
        ax.grid(axis="x", visible=False)
    axes[0].set_ylabel("number of moves")
    headline(fig, "Some moves are easy, some are hard",
          "Rounds until the plan reached 95% of its final improvement. The planner spends "
          "the same 30 on every move.")
    fig.text(0.02, 0.01, "Calibration seed 41, re-plan every block, closest-point scoring.",
             fontsize=9, color=MUTED)
    fig.subplots_adjust(left=0.07, right=0.97, top=0.78, bottom=0.17, wspace=0.18)
    save(fig, "2_effort_varies")


# ------------------------------------------------ 3. success vs energy (all)
SHOW = {  # planner -> (color, marker, size, label)
    "Original default": (INK, "o", 90, "Original LeWM planner"),
    "Fixed 30 rounds": (MUTED, "s", 70, "Always 30 rounds"),
    "Early stop": (MUTED, "^", 80, "Early stop only (prior work)"),
    "Fixed 2 rounds": (AQUA, "o", 80, "Always 2 rounds"),
    "Time-out, 0.3 s": (ORANGE, "D", 70, "Time-out 0.3 s"),
    "Controller, 0.3 s": (BLUE, "o", 130, "Controller 0.3 s"),
}
SETTINGS = ["PushT", "TwoRoom", "PushT, 64 candidates", "TwoRoom, goal 50 steps"]
NICE = {"PushT, 64 candidates": "PushT, harder (64 candidates)",
        "TwoRoom, goal 50 steps": "TwoRoom, harder (goal 50 steps away)"}


def fig_scatter():
    s = pd.read_csv(RESULTS / "4_final_test/summary.csv")
    fig, axes = plt.subplots(2, 2, figsize=(11.5, 8.6))
    for ax, st in zip(axes.flat, SETTINGS):
        d = s[(s.setting == st) & s.planner.isin(SHOW)]
        for pl in SHOW:  # fixed draw order, controller last (on top)
            r = d[d.planner == pl].iloc[0]
            c, m, size, lab = SHOW[pl]
            ax.errorbar(r.J_episode, r.success, yerr=r.success_sd, fmt="none",
                        ecolor=c, elinewidth=1.2, alpha=0.55, capsize=0)
            ax.scatter(r.J_episode, r.success, s=size, color=c, marker=m,
                       edgecolor=SURF, linewidth=1.8, zorder=3, label=lab)
        ax.set_xscale("log")
        ax.set_xticks([20, 50, 100, 200, 500], ["20", "50", "100", "200", "500"])
        ax.minorticks_off()
        ax.set_xlim(12, 1500)
        lo = 5 * int((d.success - d.success_sd).min() // 5) - 5
        ax.set_ylim(lo, 101)
        ax.set_title(NICE.get(st, st))
    for ax in axes[1]:
        ax.set_xlabel("GPU energy per episode (J, log scale)  →  less is better")
    for ax in axes[:, 0]:
        ax.set_ylabel("episodes solved (%)")
    headline(fig, "Up and to the left is better",
          "Controller and time-out land together. 'Always 2 rounds' is cheapest, "
          "but falls behind on the harder settings. Bars = spread over 3 seeds.")
    h, l = axes[0, 0].get_legend_handles_labels()
    fig.legend(h, l, loc="upper left", bbox_to_anchor=(0.02, 0.875), ncol=6, frameon=False,
               fontsize=9.5, handletextpad=0.3, columnspacing=1.2)
    fig.text(0.02, 0.01, "Final test, seeds 42–44, 50 episodes each. "
             "All except 'Original' re-plan every block with closest-point scoring.",
             fontsize=9, color=MUTED)
    fig.subplots_adjust(left=0.08, right=0.97, top=0.8, bottom=0.09, hspace=0.32, wspace=0.18)
    save(fig, "3_success_vs_energy")


# ------------------------------------------------------------- 4. headline
def fig_headline():
    s = pd.read_csv(RESULTS / "4_final_test/summary.csv").set_index(["setting", "planner"])
    a, b = "Original default", "Controller, 0.3 s"
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(11.5, 4.8), sharey=True)
    y = np.arange(len(SETTINGS))[::-1]
    for ax, col, xlab in ((ax1, "success", "episodes solved (%)"),
                          (ax2, "J_decision", "GPU energy per decision (J)")):
        va = [s.loc[(st, a), col] for st in SETTINGS]
        vb = [s.loc[(st, b), col] for st in SETTINGS]
        for yi, p, q in zip(y, va, vb):
            ax.plot([p, q], [yi, yi], color=GRID, lw=4, solid_capstyle="round", zorder=1)
        ax.scatter(va, y, s=120, color=MUTED, edgecolor=SURF, linewidth=2, zorder=3,
                   label="Original planner")
        ax.scatter(vb, y, s=120, color=BLUE, edgecolor=SURF, linewidth=2, zorder=3,
                   label="Controller (0.3 s)")
        pad = 1.2 if col == "success" else 2.5
        fmt = "{:.0f}%" if col == "success" else "{:.0f} J"
        for yi, p, q in zip(y, va, vb):
            hi, lo_ = (p, q) if p > q else (q, p)
            for v, isb in ((p, False), (q, True)):
                left = v == lo_
                ax.text(v + (-pad if left else pad), yi, fmt.format(v), va="center",
                        ha="right" if left else "left", fontsize=10.5,
                        color=BLUE if isb else INK2, weight="bold" if isb else "normal")
        ax.set_xlabel(xlab)
        ax.grid(axis="y", visible=False)
    ax1.set_xlim(40, 106)
    ax2.set_xlim(0, 104)
    ax1.set_yticks(y, [NICE.get(st, st).replace(" (", "\n(") for st in SETTINGS])
    ax1.set_title("Success: same or better")
    ax2.set_title("Energy per move: about 4× less")
    h, l = ax1.get_legend_handles_labels()
    fig.legend(h, l, loc="upper left", bbox_to_anchor=(0.02, 0.86), ncol=2, frameon=False,
               fontsize=10.5)
    headline(fig, "Same success, a quarter of the energy per move",
          "Original LeWM planner vs. the controller (re-plan every block, stop when good enough "
          "or out of time).")
    fig.text(0.02, 0.01, "Final test, seeds 42–44. Per episode the saving is smaller "
             "(more moves are planned): PushT 107 → 94 J, TwoRoom 111 → 51 J.",
             fontsize=9, color=MUTED)
    fig.subplots_adjust(left=0.17, right=0.97, top=0.72, bottom=0.16, wspace=0.12)
    save(fig, "4_headline")


# ------------------------------------------------- 5. new robots (Cube, Reacher)
def fig_new_robots():
    s = pd.read_csv(RESULTS / "5_cube_reacher/summary.csv")
    tasks = [t for t in ("Reacher", "Cube") if t in set(s.setting)]
    fig, axes = plt.subplots(1, len(tasks), figsize=(11.5, 4.9), squeeze=False)
    for ax, st in zip(axes[0], tasks):
        d = s[(s.setting == st) & s.planner.isin(SHOW)]
        for pl in SHOW:
            if pl not in set(d.planner):
                continue
            r = d[d.planner == pl].iloc[0]
            c, m, size, lab = SHOW[pl]
            ax.errorbar(r.J_episode, r.success, yerr=r.success_sd, fmt="none",
                        ecolor=c, elinewidth=1.2, alpha=0.55)
            ax.scatter(r.J_episode, r.success, s=size, color=c, marker=m,
                       edgecolor=SURF, linewidth=1.8, zorder=3, label=lab)
        ax.set_xscale("log")
        ax.minorticks_off()
        ax.xaxis.set_major_formatter(plt.FuncFormatter(lambda v, _: f"{v:g}"))
        ax.set_title(st)
        ax.set_xlabel("GPU energy per episode (J, log scale)  →  less is better")
    axes[0, 0].set_ylabel("episodes solved (%)")
    orig = s[s.planner == "Original default"].set_index("setting")
    ctrl = s[s.planner == "Controller, 0.3 s"].set_index("setting")
    parts = [f"{t}: {orig.success[t]:.0f}% → {ctrl.success[t]:.0f}% at "
             f"{orig.J_episode[t] / ctrl.J_episode[t]:.1f}× less energy" for t in tasks]
    title = "A new robot, same planner rules" if len(tasks) == 1 else "New robots, same planner rules"
    headline(fig, title, "Original → controller.  " + "   ·   ".join(parts))
    h, l = axes[0, 0].get_legend_handles_labels()
    fig.legend(h, l, loc="upper left", bbox_to_anchor=(0.02, 0.85), ncol=4, frameon=False,
               fontsize=9.5)
    fig.text(0.02, 0.01, "Seeds 42–44, 50 episodes each. Settings frozen from PushT/TwoRoom; "
             "nothing tuned on these robots except the scoring check (seed 41).",
             fontsize=9, color=MUTED)
    fig.subplots_adjust(left=0.08, right=0.97, top=0.7, bottom=0.16, wspace=0.2)
    save(fig, "5_new_robots")


# ------------------------------------------------------------- 6. battery
def fig_battery():
    r = pd.read_csv(RESULTS / "6_battery/runs.csv")
    r["setting"] = r.task.str.replace("_lewm", "").map({"pusht": "PushT, harder", "tworoom": "TwoRoom, harder"})
    r["moves"] = r.eval_budget // 5
    r["per_move"] = r.battery / r.moves
    r["who"] = np.where(r.tol.isna(), "even", "controller")
    r["J_episode"] = r.J_per_decision * r.decisions / r.episodes
    g = r.groupby(["setting", "per_move", "who"]).agg(success=("success", "mean"),
                                                      sd=("success", "std"),
                                                      J=("J_episode", "mean")).reset_index()
    settings = list(dict.fromkeys(g.setting))
    fig, axes = plt.subplots(1, len(settings), figsize=(11.5, 4.8), sharey=True, squeeze=False)
    gains = []
    for ax, st in zip(axes[0], settings):
        d = g[g.setting == st]
        levels = sorted(d.per_move.unique())
        x = np.arange(len(levels))
        for who, c, dx, lab in (("even", MUTED, -0.13, "Split evenly"),
                                ("controller", BLUE, 0.13, "Controller (spends where needed)")):
            v = d[d.who == who].set_index("per_move").loc[levels]
            ax.bar(x + dx, v.success, width=0.26, color=c, edgecolor=SURF, linewidth=2, label=lab)
            ax.errorbar(x + dx, v.success, yerr=v.sd, fmt="none", ecolor=INK2, elinewidth=1)
            for xi, s_, j in zip(x + dx, v.success, v.J):
                ax.text(xi, 3, f"{s_:.0f}%\n{j:.0f} J", ha="center", va="bottom", fontsize=9,
                        color=SURF, weight="bold")
        ev = d[d.who == "even"].set_index("per_move").success
        co = d[d.who == "controller"].set_index("per_move").success
        gains += list(co - ev)
        ax.set_xticks(x, [f"{l:g} rounds\nper move" for l in levels])
        ax.set_title(st)
        ax.grid(axis="x", visible=False)
        ax.set_ylim(0, 100)
    axes[0, 0].set_ylabel("episodes solved (%)")
    gain = np.mean(gains)
    main = (f"Same battery, {gain:+.0f} points more success" if abs(gain) >= 2
            else "Same battery, same success")
    headline(fig, main, "Each episode gets a fixed number of planning rounds. Bars show success; "
             "labels show success and energy per episode.")
    h, l = axes[0, 0].get_legend_handles_labels()
    fig.legend(h, l, loc="upper left", bbox_to_anchor=(0.02, 0.86), ncol=2, frameon=False)
    fig.text(0.02, 0.01, "Seeds 42–44, 50 episodes each. Controller settings chosen on PushT "
             "seed 41 only; TwoRoom never seen in calibration.", fontsize=9, color=MUTED)
    fig.subplots_adjust(left=0.08, right=0.97, top=0.72, bottom=0.16, wspace=0.08)
    save(fig, "6_battery")


# ------------------------------------------------------------ 7. busy GPU
def fig_busy():
    r = pd.read_csv(RESULTS / "7_busy_gpu/runs.csv")
    r["who"] = np.select([r.deadline.isna(), r.tol.isna()],
                         ["Always 7 rounds", "Time-out 0.3 s"], "Controller 0.3 s")
    g = r.groupby("who").agg(success=("success", "mean"), late=("miss_pct", "mean"))
    order = ["Always 7 rounds", "Time-out 0.3 s", "Controller 0.3 s"]
    g = g.loc[[o for o in order if o in g.index]]
    colors = {"Always 7 rounds": MUTED, "Time-out 0.3 s": ORANGE, "Controller 0.3 s": BLUE}
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(11.5, 4.4), sharey=True)
    y = np.arange(len(g))[::-1]
    for ax, col, lab, fmt in ((ax1, "late", "moves slower than 0.3 s (%)", "{:.0f}%"),
                              (ax2, "success", "episodes solved (%)", "{:.0f}%")):
        ax.barh(y, g[col], color=[colors[w] for w in g.index], height=0.6, edgecolor=SURF)
        for yi, v in zip(y, g[col]):
            ax.text(v + 1, yi, fmt.format(v), va="center", weight="bold", color=INK2)
        ax.set_xlabel(lab)
        ax.grid(axis="y", visible=False)
    ax1.set_yticks(y, g.index)
    ax1.set_title("Late moves")
    ax2.set_title("Success")
    headline(fig, "Watching the clock keeps moves on time",
             "From move 5 on, a second job uses the GPU half the time. Same success for all three; "
             "only the fixed planner runs late.")
    fig.text(0.02, 0.01, "PushT, seeds 42–44, 50 episodes each. 7 rounds is already just over 0.3 s on a free GPU. "
             "Energy not compared (the sensor also counts the second job).", fontsize=9, color=MUTED)
    fig.subplots_adjust(left=0.16, right=0.97, top=0.76, bottom=0.15, wspace=0.1)
    save(fig, "7_busy_gpu")


if __name__ == "__main__":
    fig_budget()
    fig_fix()
    fig_effort()
    fig_scatter()
    fig_headline()
    for extra, needs in ((fig_new_robots, "5_cube_reacher/summary.csv"),
                         (fig_battery, "6_battery/runs.csv"), (fig_busy, "7_busy_gpu/runs.csv")):
        if (RESULTS / needs).exists():
            extra()
