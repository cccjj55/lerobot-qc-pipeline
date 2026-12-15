# Robot demonstration quality checks

This Python pipeline checks timestamps, splits robot demonstrations at recording gaps, and flags abrupt action changes. In a synthetic recording it found a **426.7 ms gap** between frames 161 and 162. In a teleoperated pick-and-place task, interpolating across a gap that long could hide a grasp or release.

![Episode 000 with a 426.7 ms gap and six action samples flagged for review](reports/episode_audit.png)

[Reproduce the audit](#reproduce-the-audit) · [Dataset card](dataset_card.md) · [Sampling report](reports/profile.md) · [Filtering report](reports/quality.md) · [Flagged samples](reports/flags.json)

## Audit results

The [generator](pipeline/make_synthetic.py) produces three episodes with 600 frames in total using seed 7. The gap spans 5.4708–5.8975 s, about 13 times the dataset's median interval of 33.2 ms. Timestamps alone cannot establish how many frames were lost.

| Stage | Check | Result |
| --- | --- | --- |
| [Input validation](pipeline/episode.py) | Reject repeated or decreasing timestamps, nonfinite values, empty vectors and dimension changes. Report the file and line. | 3 episodes accepted |
| [Gap detection](pipeline/profile.py) | Split when an interval exceeds 2.5 times the episode median. | 1 split |
| [Resampling](pipeline/quality.py) | Interpolate at 30 Hz within each segment and stop at the last available timestamp. | 599 samples |
| [Action screening](reports/flags.json) | Flag absolute first differences above the median plus six scaled median absolute deviations, per segment and dimension. | 12 flagged (2.00%), 587 retained |

Filtering leaves irregular timestamps. Fast movements can trigger the detector, and a single spike can affect adjacent samples. Review the original segment before correcting, splitting or discarding it.

The example uses synthetic JSONL. It does not export a standard LeRobot dataset or evaluate hardware or training performance.

## Reproduce the audit

Run from the repository root with a fresh input directory.

```bash
python -m pip install pytest matplotlib
python pipeline/make_synthetic.py --data data --n-episodes 3 --frames 200 --seed 7
python pipeline/profile.py --data data --synthetic
python pipeline/quality.py --data data --target-hz 30 --k 6 --out clean --synthetic
python -m pipeline.audit_example
python -m pytest tests -q
```

The profile and quality reports read the input directory. The [plot script](pipeline/audit_example.py) recreates the seeded example in memory and writes the chart and flagged samples. The 14 tests cover malformed input, gaps, zero MAD, time boundaries and invalid sample rates.

## Audit recorded episodes

Use one `episode_*.jsonl` file per episode. Each row needs a timestamp in seconds and fixed-length observation and action vectors. The output retains only these three fields. Preserve the raw logs in a separate directory.

```json
{"t": 1.2333, "obs": [0.12, -0.03, 0.44, 0.01, 0.0, 0.98], "action": [0.31, -0.02, 0.05]}
```

```bash
python pipeline/profile.py --data recordings --out review/profile.md
python pipeline/quality.py --data recordings --out review/episodes --report review/quality.md
```

[Warehouse navigation and UR5e picking tests](https://github.com/cccjj55/nav2-mission-fsm)
