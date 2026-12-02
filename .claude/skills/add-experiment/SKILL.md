---
name: add-experiment
description: Add a new experiment (new robot, planner, device or test) to this repo the same way the existing ones were done, from question to README. Use when the user wants to run, add or report a new experiment or result.
---

# Add an experiment

One experiment = one question, one script, one results folder, one figure.

1. **Name it.** Next free number: `experiments/<n>_<short_name>.sh` and `results/<n>_<short_name>/`.
   Write the question in one sentence at the top of the script and in `results/README.md`.
2. **Write the script** like `experiments/7_busy_gpu.sh`: `cd "$(dirname "$0")/.."`,
   `PY=${PY:-python}`, one `run.py` line per planner, all rows into `results/<n>_.../runs.csv`.
   New settings go in the `study:` block of `configs/*.yaml` and in `# >>> STUDY` blocks only.
3. **Calibrate on seed 41 only.** Write the rule for choosing settings *before* looking at
   results, then write the choice to `results/<n>_.../FREEZE.md`.
4. **Ask the human before any GPU run.** Give the command and the expected duration. Never
   start it yourself.
5. **Test on seeds 42, 43, 44**, 50 episodes each. Keep every row, failures included.
6. **Summarize and plot:** `python tools/summarize.py results/<n>_...`, then add one
   `fig_<name>()` to `figures/make_figures.py` (headline title = the takeaway, in plain words).
7. **Numbers:** add any number the text quotes to `tools/make_numbers.py`. Then run
   `python tools/make_numbers.py && python figures/make_page.py` (updates `docs/` and the README table).
8. **Write it up:** a section in `RESULTS.md` (table, 2–3 bullets, caveats), a line in
   `CHANGELOG.md`, tick it in `ROADMAP.md`. Run `python tools/scrub_logs.py` and `pytest tests`.

Done when: the figure exists, the README table and page show the new rows, and every
number in the text traces to a CSV.
