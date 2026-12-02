"""Make the GPU busy: a second job that keeps multiplying big matrices.

Used by the busy-GPU test (study.busy_after): from that planning call on, this runs
next to the planner, so every planning round gets slower, like a robot whose GPU
is also running vision or another model.

    python tools/busy_gpu.py [share]      share = fraction of time busy (default 0.5)
"""
import sys
import time

import torch

share = float(sys.argv[1]) if len(sys.argv) > 1 else 0.5
a = torch.randn(4096, 4096, device="cuda", dtype=torch.float16)
started = False
while True:
    t0 = time.perf_counter()
    for _ in range(20):
        a = (a @ a).clamp_(-1, 1)
    torch.cuda.synchronize()
    busy = time.perf_counter() - t0
    if not started:
        print("busy", flush=True)                # tell the planner we are running
        started = True
    time.sleep(busy * (1 - share) / share)      # rest so that busy time = share
