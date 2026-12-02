# Step 2: design frozen (2026-11-29 00:25), from seed-41 results only

Rule (fixed before Step 1 ran): a setting is "hard" if a fixed 2-round budget
scores >= 10 points below a 30-round budget. Each task's final test uses its
normal setting plus its hardest such setting.

| Task | Setting | 2 rounds | 30 rounds | Gap | Hard? |
|---|---|---|---|---|---|
| PushT | 64 candidates | 72% | 98% | 26 | yes (hardest) |
| PushT | 32 candidates | 70% | 88% | 18 | yes |
| PushT | goal 50 steps | 50% | 58% | 8 | no |
| TwoRoom | 64 candidates | 76% | 78% | 2 | no |
| TwoRoom | 32 candidates | 74% | 72% | -2 | no |
| TwoRoom | goal 50 steps | 64% | 84% | 20 | yes (hardest) |

Frozen planners (step3_final.sh): original default; fixed 2 rounds; fixed 30
rounds; early stop (5% over 3 rounds); time-out 0.3 s; controller 0.3 s;
time-out 0.6 s -> 0.3 s from call 5; controller 0.6 s -> 0.3 s from call 5.
All except the original default: re-plan every block, closest-approach cost.

Hard settings in the final test:
  PushT:   solver.num_samples=64 solver.topk=30
  TwoRoom: eval.goal_offset_steps=50 eval.eval_budget=100
