"""The planner used in this study: the official LeWM planner (CEM) that can stop early.

CEM plans a move like this: try 300 random action plans in the model's imagination,
keep the 30 best, try 300 new plans near those, and repeat for up to 30 rounds.
This file adds two reasons to stop before round 30:

  1. Good enough  - the best plans improved by less than 5% over the last 3 rounds.
  2. Out of time  - one more round (assumed as long as the last one) would miss the deadline.
  3. Battery      - each episode gets a fixed number of rounds in total ("battery").
                    A move may use up to `borrow` x its fair share (rounds left / moves left),
                    always keeping 1 round for every move still to come.
                    Easy moves that stop early (rule 1) save rounds for hard moves later.

The `solve` method below is the official stable-worldmodel 0.1.1 code, copied
unchanged; the only additions sit between ">>> STUDY" and "<<< STUDY" lines.
With good_enough=None and deadline=None it behaves exactly like the official planner.
"""
import time

import numpy as np
import torch
from stable_worldmodel.solver.cem import CEMSolver
from stable_worldmodel.solver.utils import prepare_init_action


def closest_point_cost(self, info_dict):
    """Score a plan by how close it ever gets to the goal (the official cost only
    looks at where the plan ENDS). This is what makes re-planning after every move work."""
    future = info_dict["predicted_emb"][..., 1:, :]          # skip the current state
    goal = info_dict["goal_emb"][..., -1:, :].detach()
    return ((future - goal) ** 2).sum(dim=-1).amin(dim=-1)


class Controller(CEMSolver):
    def __init__(self, *args, good_enough=None, window=3,
                 deadline=None, deadline_late=None, late_after=None,
                 battery=None, borrow=1, moves_per_episode=10, **kwargs):
        super().__init__(*args, **kwargs)
        self.good_enough, self.window = good_enough, window
        self.deadline, self.deadline_late, self.late_after = deadline, deadline_late, late_after
        self.battery, self.borrow, self.moves_per_episode = battery, borrow, moves_per_episode
        self.rounds_left = {}    # episode -> rounds left in its battery
        self.moves_done = {}     # episode -> moves planned so far
        self.n_calls = 0
        self.moves = []          # one entry per move: rounds used, seconds

    def rounds_allowed(self, episode):
        """Rule 3: up to `borrow` x the fair share, keeping 1 round per move still to come."""
        if self.battery is None:
            return self.n_steps
        left = self.rounds_left.setdefault(episode, self.battery)
        moves_left = max(1, self.moves_per_episode - self.moves_done.get(episode, 0))
        fair_share = left // moves_left
        return max(1, min(self.n_steps, self.borrow * fair_share, left - (moves_left - 1)))

    def current_deadline(self):
        busy = self.late_after is not None and self.n_calls >= self.late_after
        return self.deadline_late if busy else self.deadline

    def plan_stopped_improving(self, history):
        if self.good_enough is None or len(history) <= self.window:
            return False
        old, new = history[-1 - self.window], history[-1]
        return (old - new) / max(abs(old), 1e-8) < self.good_enough

    @torch.inference_mode()
    def solve(
        self, info_dict: dict, init_action: torch.Tensor | None = None
    ) -> dict:
        """Solve the planning problem using Cross Entropy Method."""
        # >>> STUDY: which deadline applies to this planning call
        deadline = self.current_deadline()
        self.n_calls += 1
        # <<< STUDY
        start_time = time.time()
        outputs = {
            'costs': [],
            'mean': [],  # History of means
            'var': [],  # History of vars
        }

        # Batch size is taken from info_dict so callers can solve for a subset of envs
        total_envs = len(next(iter(info_dict.values())))

        # -- warm-start from actor if model is Actionable, else zero-pad
        init_action = prepare_init_action(
            self.model,
            info_dict,
            init_action,
            self.horizon,
            n_envs=total_envs,
            action_dim=self.action_dim,
        )

        # -- initialize the action distribution globally
        mean, var = self.init_action_distrib(total_envs, init_action)
        mean = mean.to(self.device)
        var = var.to(self.device)

        for cb in self.callbacks:
            cb.reset()

        # --- Iterate over batches ---
        for start_idx in range(0, total_envs, self.batch_size):
            end_idx = min(start_idx + self.batch_size, total_envs)
            current_bs = end_idx - start_idx

            # Slice Distribution Parameters for current batch
            batch_mean = mean[start_idx:end_idx]
            batch_var = var[start_idx:end_idx]

            # Expand Info Dict for current batch
            expanded_infos = {}
            for k, v in info_dict.items():
                v_batch = v[start_idx:end_idx]
                if torch.is_tensor(v):
                    target_dtype = (
                        self.dtype if v_batch.is_floating_point() else None
                    )
                    v_batch = (
                        v_batch.to(device=self.device, dtype=target_dtype)
                        .unsqueeze(1)
                        .expand(
                            current_bs,
                            self.num_samples,
                            *v_batch.shape[1:],
                        )
                    )
                elif isinstance(v, np.ndarray):
                    v_batch = np.repeat(
                        v_batch[:, None, ...], self.num_samples, axis=1
                    )
                expanded_infos[k] = v_batch

            # Optimization Loop
            final_batch_cost = None
            # >>> STUDY: start the clock for this move
            history, t_start = [], time.perf_counter()
            t_round = t_start
            # finished episodes leave the batch, so use the episode id run.py attaches
            ids = info_dict.get("episode_id")
            episode = int(ids[start_idx]) if ids is not None else start_idx
            allowed = self.rounds_allowed(episode)
            # <<< STUDY

            for cb in self.callbacks:
                cb.start_batch()

            for step in range(self.n_steps):
                # Sample action sequences: (Batch, Num_Samples, Horizon, Dim)
                candidates = torch.randn(
                    current_bs,
                    self.num_samples,
                    self.horizon,
                    self.action_dim,
                    generator=self.torch_gen,
                    device=self.device,
                    dtype=self.dtype,
                )

                # Scale and shift: (Batch, N, H, D) * (Batch, 1, H, D) + (Batch, 1, H, D)
                candidates = candidates * batch_var.unsqueeze(
                    1
                ) + batch_mean.unsqueeze(1)

                # Force the first sample to be the current mean
                candidates[:, 0] = batch_mean

                # Evaluate candidates
                costs = self.model.get_cost(expanded_infos, candidates)

                assert isinstance(costs, torch.Tensor), (
                    f'Expected cost to be a torch.Tensor, got {type(costs)}'
                )
                assert (
                    costs.ndim == 2
                    and costs.shape[0] == current_bs
                    and costs.shape[1] == self.num_samples
                ), (
                    f'Expected cost to be of shape ({current_bs}, {self.num_samples}), got {costs.shape}'
                )

                # Select Top-K
                # topk_vals: (Batch, K), topk_inds: (Batch, K)
                topk_vals, topk_inds = torch.topk(
                    costs, k=self.topk, dim=1, largest=False
                )

                # Gather Top-K Candidates
                # We need to select the specific candidates corresponding to topk_inds
                batch_indices = (
                    torch.arange(current_bs, device=self.device)
                    .unsqueeze(1)
                    .expand(-1, self.topk)
                )

                # Indexing: candidates[batch_idx, sample_idx]
                # Result shape: (Batch, K, Horizon, Dim)
                topk_candidates = candidates[batch_indices, topk_inds]

                # Update Mean and Variance based on Top-K
                prev_mean = batch_mean
                prev_var = batch_var
                batch_mean = topk_candidates.mean(dim=1)
                batch_var = topk_candidates.std(dim=1)

                for cb in self.callbacks:
                    cb(
                        step=step,
                        candidates=candidates,
                        costs=costs,
                        topk_vals=topk_vals,
                        topk_inds=topk_inds,
                        topk_candidates=topk_candidates,
                        mean=batch_mean,
                        var=batch_var,
                        prev_mean=prev_mean,
                        prev_var=prev_var,
                    )

                # Update final cost for logging
                # We average the cost of the top elites
                final_batch_cost = topk_vals.mean(dim=1).cpu().tolist()

                # >>> STUDY: the stopping rules
                if step + 1 >= allowed:                       # rule 3: battery
                    break
                history.append(topk_vals.mean().item())
                if self.plan_stopped_improving(history):      # rule 1: good enough
                    break
                now = time.perf_counter()
                last_round, t_round = now - t_round, now
                if deadline is not None and (now - t_start) + last_round > deadline:
                    break                                     # rule 2: out of time
                # <<< STUDY

            # >>> STUDY: remember how much this move used
            self.moves.append(dict(rounds=step + 1, call=self.n_calls - 1,
                                   sec=time.perf_counter() - t_start))
            if self.battery is not None:
                self.rounds_left[episode] -= step + 1
                self.moves_done[episode] = self.moves_done.get(episode, 0) + 1
            # <<< STUDY

            # Write results back to global storage
            mean[start_idx:end_idx] = batch_mean
            var[start_idx:end_idx] = batch_var

            # Store history/metadata
            outputs['costs'].extend(final_batch_cost)

        outputs['actions'] = mean.detach().cpu()
        outputs['mean'] = [mean.detach().cpu()]
        outputs['var'] = [var.detach().cpu()]

        if self.callbacks:
            outputs['callbacks'] = {}
            for cb in self.callbacks:
                cb.end_solve()
                outputs['callbacks'][cb.output_key] = cb.history

        print(f'CEM solve time: {time.time() - start_time:.4f} seconds')
        return outputs
