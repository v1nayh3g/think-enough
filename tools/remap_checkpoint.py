"""Make a released LeWM checkpoint load with transformers 5.

The Hugging Face checkpoints were saved with transformers-4 ViT layer names.
tools/checkpoint_keys.json maps every old name to its transformers-5 name. It was
learned once from a hand-converted PushT checkpoint by matching identical tensors
(learn_mapping below), and works for all four LeWM checkpoints.

Usage:  python tools/remap_checkpoint.py <checkpoint_folder>
        (folder holds weights.pt from Hugging Face; the original is kept as
         weights_hf4_original.bin, and weights.pt is rewritten)
"""
import shutil
import sys
from pathlib import Path

import json

import torch

KEYS = Path(__file__).with_name("checkpoint_keys.json")
REF = Path.home() / ".stable-wm" / "checkpoints" / "pusht_lewm"   # only for learn_mapping


def learn_mapping():
    old = torch.load(REF / "weights_hf4_original.bin", map_location="cpu")
    new = torch.load(REF / "weights.pt", map_location="cpu")
    mapping, unused = {}, dict(new)
    for k_old, t in old.items():
        if k_old in unused and torch.equal(unused[k_old], t):
            mapping[k_old] = k_old
            unused.pop(k_old)
            continue
        match = [k for k, u in unused.items() if u.shape == t.shape and torch.equal(u, t)]
        if len(match) != 1:
            raise RuntimeError(f"no unique match for {k_old}: {match[:3]}")
        mapping[k_old] = match[0]
        unused.pop(match[0])
    return mapping


def main(folder):
    folder = Path(folder)
    src = folder / "weights.pt"
    backup = folder / "weights_hf4_original.bin"
    if not backup.exists():
        shutil.copy(src, backup)
    state = torch.load(backup, map_location="cpu")
    mapping = json.loads(KEYS.read_text()) if KEYS.exists() else learn_mapping()
    missing = set(state) - set(mapping)
    if missing:
        raise RuntimeError(f"keys not in the PushT mapping: {sorted(missing)[:5]}")
    torch.save({mapping[k]: v for k, v in state.items()}, src)
    print(f"remapped {len(state)} tensors -> {src}")


if __name__ == "__main__":
    main(sys.argv[1])
