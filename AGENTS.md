# AGENTS.md

Guide for AI coding agents (and humans) working in this repo. Read `README.md` first.

## What this repo is

A study of how much a robot should plan before each move. LeWorldModel (pretrained, never
retrained) plus a CEM planner that can stop early. Every claim comes from a CSV in `results/`.

## Commands

```bash
python tools/summarize.py results/<folder>    # runs.csv -> summary.csv (average over seeds)
python figures/make_figures.py                # every plot      -> results/figures/
python figures/make_hero.py                   # README animation
python tools/make_numbers.py                  # every number    -> results/numbers/numbers.tex
python figures/make_page.py                   # docs/ page data and the README results table
python tools/scrub_logs.py                    # remove personal paths from logs before committing
pytest tests                                  # CPU-only checks of the stopping rules
```

GPU runs: `python run.py --config-name=<task> policy=<task>_lewm ...` or `bash experiments/<n>_<name>.sh`.

## Rules that matter

- **Never start a GPU experiment unless the human explicitly asks you to.** Runs take hours,
  and two GPU jobs at once corrupt the energy numbers (one GPU job at a time).
- **Never type a number into a figure, table, README or paper by hand.** Generate it from a CSV
  (`make_numbers.py`, `make_page.py`). If a number has no generator, add one.
- **Design on seed 41 only.** Seeds 42–44 are the test set. Write the frozen choice to
  `results/<folder>/FREEZE.md` *before* running seeds 42–44.
- **Log every run, failures included.** Never delete rows from a `runs.csv`.
- **Do not edit official code outside `# >>> STUDY` / `# <<< STUDY` blocks** in `run.py`,
  `planner.py` (`solve`) and `configs/`. With every rule off, the planner must stay identical
  to the official one.
- **Never change `run.py` or the CSV columns while an experiment is running.** Rows would mix schemas.
- **Keep it simple.** Short scripts, plain names, one idea per figure. No frameworks.

## Gotchas

- `stable-worldmodel` must stay at **0.1.1**: newer versions renamed the planner API.
- LeWM checkpoints need `tools/remap_checkpoint.py` once (transformers 5 renamed ViT layers).
- Reacher and Cube need MuJoCo: Linux/WSL2 only. 50 robots at once may not fit in memory:
  use `study.group=25` (same episodes).
- Scripts edited on Windows may get CRLF line endings that bash cannot run. Convert to LF.
- Stopping a queue of runs does not stop a `run.py` already started. Check before restarting.
- Energy is GPU-only (NVML via Zeus) and counts *everything* on the GPU.

## Adding an experiment

Use the `add-experiment` skill (`.claude/skills/add-experiment/SKILL.md`). It is a short
checklist that keeps a new experiment consistent with the ones already here.
