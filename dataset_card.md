# Synthetic demonstration dataset

These JSONL episodes exercise timestamp validation, gap detection and action screening. The [generator](pipeline/make_synthetic.py) produces all values without human demonstrations, cameras or robot hardware.

| Field | Definition |
| --- | --- |
| Generation | Seed 7, three consecutive episodes of 200 frames each |
| Timing | 20.3 s total, 33.2 ms median sampling interval |
| `t` | Strictly increasing time in seconds within each episode |
| `obs` | Two periodic signals, a yaw random walk, linear progress and two constants |
| `action` | Two noisy periodic signals and a scaled yaw value, without physical calibration |
| Perturbations | Sampling jitter, random gaps and spikes in the first action dimension |

The [sampling report](reports/profile.md) identifies one gap in the first episode. The pipeline interpolates each continuous segment independently. For each action dimension and segment, it flags absolute first differences above their median plus six scaled median absolute deviations. The MAD scale factor is 1.4826.

The [filtering report](reports/quality.md) lists 12 flagged samples out of 599. The [review file](reports/flags.json) records their timestamps and vectors. There are no human labels. These checks measure pipeline behavior only. They cannot establish training accuracy, missed detection rates on real logs or task success.
