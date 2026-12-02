# Third-party code

This repo builds on two MIT-licensed projects. Their licenses are in `licenses/`.

| What | From | License |
|---|---|---|
| `run.py` (the official evaluation, commit `8edfeb3`) and the task configs in `configs/` | [LeWorldModel](https://github.com/lucas-maes/le-wm) | MIT, © 2026 Lucas Maes ([text](licenses/LeWM.txt)) |
| `Controller.solve()` in `planner.py` (the CEM loop, copied from 0.1.1) | [stable-worldmodel](https://github.com/galilai-group/stable-worldmodel) | MIT, © 2026 GalilAI-group ([text](licenses/stable-worldmodel.txt)) |

Every line we added to those files sits between `# >>> STUDY` and `# <<< STUDY`.
The pretrained LeWM checkpoints are downloaded separately and are not part of this repo.
