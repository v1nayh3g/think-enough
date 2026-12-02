"""CPU checks of the planner's stopping rules and of the saved results. No GPU, no model.

    pytest tests
"""
import json
import sys
import types
from pathlib import Path

import pytest

torch = pytest.importorskip("torch")
ROOT = Path(__file__).resolve().parent.parent
sys.path[:0] = [str(ROOT), str(ROOT / "figures")]


# planner.py subclasses stable-worldmodel's CEMSolver; a stand-in is enough for the rules
class _FakeCEM:
    def __init__(self, *args, n_steps=30, **kwargs):
        self.n_steps = n_steps


for name in ["stable_worldmodel", "stable_worldmodel.solver",
             "stable_worldmodel.solver.cem", "stable_worldmodel.solver.utils"]:
    sys.modules.setdefault(name, types.ModuleType(name))
sys.modules["stable_worldmodel.solver.cem"].CEMSolver = _FakeCEM
sys.modules["stable_worldmodel.solver.utils"].prepare_init_action = None

from planner import Controller, closest_point_cost  # noqa: E402


def test_rules_off_means_official_planner():
    c = Controller()
    assert c.rounds_allowed(0) == 30
    assert not c.plan_stopped_improving([10, 9, 8, 7, 6, 5])
    assert c.current_deadline() is None


def test_good_enough_stops_when_improvement_is_small():
    c = Controller(good_enough=0.05, window=3)
    assert not c.plan_stopped_improving([100, 50, 25])            # too few rounds to judge
    assert not c.plan_stopped_improving([100, 50, 25, 12])        # still improving fast
    assert c.plan_stopped_improving([100, 10.0, 9.9, 9.8, 9.7])   # < 5% over 3 rounds


def test_deadline_tightens_after_late_after_calls():
    c = Controller(deadline=0.6, deadline_late=0.3, late_after=5)
    assert c.current_deadline() == 0.6
    c.n_calls = 5
    assert c.current_deadline() == 0.3


def test_battery_keeps_one_round_for_every_move_left():
    c = Controller(battery=20, borrow=2, moves_per_episode=10)
    assert c.rounds_allowed(0) == 4                 # fair share 2, may borrow 2x
    c.rounds_left[0], c.moves_done[0] = 3, 7        # 3 rounds left, 3 moves left
    assert c.rounds_allowed(0) == 1


def test_closest_point_scores_the_best_point_not_the_end():
    goal = torch.zeros(1, 1, 1, 2)
    path = torch.tensor([[[[5.0, 0], [1.0, 0], [3.0, 0]]]])   # start, closest, end
    cost = closest_point_cost(None, {"predicted_emb": path, "goal_emb": goal})
    assert cost.item() == pytest.approx(1.0)


def test_readme_animation_replays_the_same_rule():
    import make_hero
    log = [json.loads(l) for l in open(ROOT / "results/2_effort/pusht_rounds.jsonl")]
    c = Controller(good_enough=make_hero.TOL, window=make_hero.WINDOW)
    for move in log[:50]:
        curve, stop = move["elite_mean"], len(move["elite_mean"])
        for k in range(1, len(curve) + 1):
            if c.plan_stopped_improving(curve[:k]):
                stop = k
                break
        assert make_hero.stop_round(curve) == stop


def test_every_summary_has_three_seeds():
    import pandas as pd
    for path in ROOT.glob("results/*/summary.csv"):
        s = pd.read_csv(path)
        assert (s.seeds == 3).all(), path
        assert s.success.between(0, 100).all(), path
