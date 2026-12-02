# Battery controller frozen 2026-11-30 01:40, from PushT (64 candidates) seed 41 only

Rule (written before calibrating): highest success averaged over both batteries;
ties within 2 points go to the one using less energy.

| Variant | battery 20 | battery 30 | average | J/move (20, 30) |
|---|---|---|---|---|
| even split | 76% | 84% | 80% | 3.18, 4.39 |
| borrow 1, window 1 | 72% | 78% | 75% | 3.13, 3.69 |
| borrow 1, window 3 | 78% | 82% | 80% | 2.91, 4.19 |
| borrow 2, window 1 | 82% | 84% | **83%** | 3.24, 4.45 |
| borrow 2, window 3 | 76% | 90% | 83% | 3.27, 5.06 |

Frozen: borrow 2, window 1 (ties borrow 2 / window 3, uses less energy).
Final test: PushT and TwoRoom (TwoRoom never used in calibration), seeds 42-44.
