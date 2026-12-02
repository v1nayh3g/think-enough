"""One experiment run = the official LeWM evaluation (50 episodes) + our measurements.

This is the official le-wm eval.py (commit 8edfeb3). Our additions sit between
">>> STUDY" and "<<< STUDY" lines; they do three things:
  1. optionally swap in closest-point scoring           (study.closest_point)
  2. wrap the planner in a Meter (time + GPU energy)    (study.rounds_log, fp16)
  3. append one row per run to a CSV                    (study.csv)

Example:  python run.py --config-name=pusht policy=pusht_lewm
"""
import os

os.environ["MUJOCO_GL"] = "egl"

import time
from pathlib import Path

import hydra
import numpy as np
import stable_pretraining as spt
import torch
from omegaconf import DictConfig, OmegaConf
from sklearn import preprocessing
from torchvision.transforms import v2 as transforms
import stable_worldmodel as swm

# >>> STUDY
import csv
import types

from meter import Meter
from planner import closest_point_cost
# <<< STUDY

def img_transform(cfg):
    transform = transforms.Compose(
        [
            transforms.ToImage(),
            transforms.ToDtype(torch.float32, scale=True),
            transforms.Normalize(**spt.data.dataset_stats.ImageNet),
            transforms.Resize(size=cfg.eval.img_size),
        ]
    )
    return transform


def get_episodes_length(dataset, episodes):
    col_name = "episode_idx" if "episode_idx" in dataset.column_names else "ep_idx"

    episode_idx = dataset.get_col_data(col_name)
    step_idx = dataset.get_col_data("step_idx")
    lengths = []
    for ep_id in episodes:
        lengths.append(np.max(step_idx[episode_idx == ep_id]) + 1)
    return np.array(lengths)


def get_dataset(cfg, dataset_name):
    dataset_path = Path(cfg.cache_dir or swm.data.utils.get_cache_dir())
    dataset = swm.data.HDF5Dataset(
        dataset_name,
        keys_to_cache=cfg.dataset.keys_to_cache,
        cache_dir=dataset_path,
    )
    return dataset

@hydra.main(version_base=None, config_path="./configs", config_name="pusht")
def run(cfg: DictConfig):
    """Run evaluation of dinowm vs random policy."""
    assert (
        cfg.plan_config.horizon * cfg.plan_config.action_block <= cfg.eval.eval_budget
    ), "Planning horizon must be smaller than or equal to eval_budget"

    # create world environment
    cfg.world.max_episode_steps = 2 * cfg.eval.eval_budget
    # >>> STUDY: optionally simulate the episodes in groups (less memory, same episodes)
    group = cfg.study.get("group") or cfg.eval.num_eval
    assert cfg.eval.num_eval % group == 0, "num_eval must be a multiple of study.group"
    cfg.world.num_envs = group
    # <<< STUDY
    world = swm.World(**cfg.world, image_shape=(224, 224))

    # create the transform
    transform = {
        "pixels": img_transform(cfg),
        "goal": img_transform(cfg),
    }

    dataset = get_dataset(cfg, cfg.eval.dataset_name)
    stats_dataset = dataset  # get_dataset(cfg, cfg.dataset.stats)
    col_name = "episode_idx" if "episode_idx" in dataset.column_names else "ep_idx"
    ep_indices, _ = np.unique(stats_dataset.get_col_data(col_name), return_index=True)

    process = {}
    for col in cfg.dataset.keys_to_cache:
        if col in ["pixels"]:
            continue
        processor = preprocessing.StandardScaler()
        col_data = stats_dataset.get_col_data(col)
        col_data = col_data[~np.isnan(col_data).any(axis=1)]
        processor.fit(col_data)
        process[col] = processor

        if col != "action":
            process[f"goal_{col}"] = process[col]

    # -- run evaluation
    policy = cfg.get("policy", "random")

    if policy != "random":
        model = swm.wm.utils.load_pretrained(cfg.policy)
        model = model.to("cuda")
        model = model.eval()
        model.requires_grad_(False)
        model.interpolate_pos_encoding = True
        # >>> STUDY
        if cfg.study.closest_point:
            model.criterion = types.MethodType(closest_point_cost, model)
        # <<< STUDY
        config = swm.PlanConfig(**cfg.plan_config)
        solver = hydra.utils.instantiate(cfg.solver, model=model)
        # >>> STUDY
        pc = cfg.plan_config     # moves per episode, for the battery (rule 3)
        solver.moves_per_episode = cfg.eval.eval_budget // (pc.action_block * pc.receding_horizon)
        log = cfg.study.rounds_log and str(Path(__file__).parent / cfg.study.rounds_log)
        solver = Meter(solver, rounds_log=log, busy_after=cfg.study.get("busy_after"),
                       busy_share=cfg.study.get("busy_share", 0.5))
        # <<< STUDY
        policy = swm.policy.WorldModelPolicy(
            solver=solver, config=config, process=process, transform=transform
        )

        # >>> STUDY: tag each episode with a fixed id (finished ones leave the batch)
        prepare = policy._prepare_info
        def prepare_with_ids(info):
            out = prepare(info)
            out["episode_id"] = np.array([str(i) for i in range(policy.env.num_envs)])
            return out
        policy._prepare_info = prepare_with_ids
        # <<< STUDY

    else:
        policy = swm.policy.RandomPolicy()

    results_path = (
        Path(swm.data.utils.get_cache_dir(), cfg.policy).parent
        if cfg.policy != "random"
        else Path(__file__).parent
    )

    # sample the episodes and the starting indices
    episode_len = get_episodes_length(dataset, ep_indices)
    max_start_idx = episode_len - cfg.eval.goal_offset_steps - 1
    max_start_idx_dict = {ep_id: max_start_idx[i] for i, ep_id in enumerate(ep_indices)}
    # Map each dataset row’s episode_idx to its max_start_idx
    col_name = "episode_idx" if "episode_idx" in dataset.column_names else "ep_idx"
    max_start_per_row = np.array(
        [max_start_idx_dict[ep_id] for ep_id in dataset.get_col_data(col_name)]
    )

    # remove all the lines of dataset for which dataset['step_idx'] > max_start_per_row
    valid_mask = dataset.get_col_data("step_idx") <= max_start_per_row
    valid_indices = np.nonzero(valid_mask)[0]
    print(valid_mask.sum(), "valid starting points found for evaluation.")

    g = np.random.default_rng(cfg.seed)
    random_episode_indices = g.choice(
        len(valid_indices) - 1, size=cfg.eval.num_eval, replace=False
    )

    # sort increasingly to avoid issues with HDF5Dataset indexing
    random_episode_indices = np.sort(valid_indices[random_episode_indices])

    print(random_episode_indices)

    eval_episodes = dataset.get_row_data(random_episode_indices)[col_name]
    eval_start_idx = dataset.get_row_data(random_episode_indices)["step_idx"]

    if len(eval_episodes) < cfg.eval.num_eval:
        raise ValueError("Not enough episodes with sufficient length for evaluation.")

    world.set_policy(policy)

    results_path.mkdir(parents=True, exist_ok=True)

    start_time = time.time()
    # >>> STUDY: half precision option, and episodes run in groups of `group`
    successes = []
    for g0 in range(0, cfg.eval.num_eval, group):
        part = slice(g0, g0 + group)
        if isinstance(policy, swm.policy.WorldModelPolicy):   # fresh battery per episode
            policy.solver.planner.__dict__.get("rounds_left", {}).clear()
            policy.solver.planner.__dict__.get("moves_done", {}).clear()
        with torch.inference_mode(), torch.autocast("cuda", torch.float16, enabled=cfg.study.fp16):
            m = world.evaluate(
                dataset=dataset,
                start_steps=eval_start_idx[part].tolist(),
                goal_offset=cfg.eval.goal_offset_steps,
                eval_budget=cfg.eval.eval_budget,
                episodes_idx=eval_episodes[part].tolist(),
                callables=OmegaConf.to_container(cfg.eval.get("callables"), resolve=True),
                video=results_path,
            )
        successes.append(np.asarray(m["episode_successes"]))
    if len(successes) == 1:
        metrics = m
    else:
        done = np.concatenate(successes)
        metrics = dict(success_rate=100 * float(done.mean()), episode_successes=done, seeds=None)
    # <<< STUDY
    end_time = time.time()
    
    print(metrics)

    results_path = results_path / cfg.output.filename
    results_path.parent.mkdir(parents=True, exist_ok=True)

    with results_path.open("a") as f:
        f.write("\n")  # separate from previous runs

        f.write("==== CONFIG ====\n")
        f.write(OmegaConf.to_yaml(cfg))
        f.write("\n")

        f.write("==== RESULTS ====\n")
        f.write(f"metrics: {metrics}\n")
        f.write(f"evaluation_time: {end_time - start_time} seconds\n")

    # >>> STUDY
    if isinstance(policy, swm.policy.WorldModelPolicy):
        save_row(cfg, metrics, policy.solver)
    # <<< STUDY


# >>> STUDY
def save_row(cfg, metrics, meter):
    """Append one CSV row: what was run -> success, time and energy per move."""
    s, st = cfg.solver, cfg.study
    moves = getattr(meter.planner, "moves", [])   # only the Controller keeps this

    def limit(m):                                  # deadline that applied to move m
        busy = st.late_after is not None and m["call"] >= st.late_after
        return st.deadline_late if busy else (st.deadline or st.get("target_sec"))

    row = dict(
        task=cfg.policy, goal_offset=cfg.eval.goal_offset_steps, eval_budget=cfg.eval.eval_budget,
        solver=s._target_.split(".")[-1], samples=s.num_samples, iters=s.n_steps, topk=s.topk,
        horizon=cfg.plan_config.horizon, receding=cfg.plan_config.receding_horizon,
        amp=st.fp16, cost_any_step=st.closest_point, seed=cfg.seed, episodes=cfg.eval.num_eval,
        predictor_calls=s.num_samples * s.n_steps * cfg.plan_config.horizon,
        success=float(metrics["success_rate"]), **meter.summary(),
        tol=s.get("good_enough"), deadline=st.deadline, deadline_late=st.deadline_late,
        late_after=st.late_after, battery=st.get("battery"), borrow=s.get("borrow"), window=s.get("window"),
        rounds_mean=float(np.mean([m["rounds"] for m in moves])) if moves else None,
        miss_pct=100 * float(np.mean([m["sec"] > limit(m) for m in moves]))
        if moves and (st.deadline or st.get("target_sec")) is not None else None,
        busy_after=st.get("busy_after"),
    )
    path = Path(__file__).parent / st.csv
    path.parent.mkdir(parents=True, exist_ok=True)
    new_file = not path.exists()
    with path.open("a", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=list(row))
        if new_file:
            writer.writeheader()
        writer.writerow(row)
    print("STUDY ROW:", row)
# <<< STUDY


if __name__ == "__main__":
    run()
