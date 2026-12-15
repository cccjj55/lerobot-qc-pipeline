# Quality report

> This report uses synthetic episodes.

- Target rate of 30 Hz
- Remove frames with an absolute action difference above the median + 6 × scaled MAD for that dimension and segment.
- 599 resampled frames, 587 retained, 12 removed (2.00%)

| Episode | Input | Resampled | Retained | Removed (%) | Flags by dimension |
| --- | --- | --- | --- | --- | --- |
| episode_000.jsonl | 200 | 201 | 195 | 2.99% | dim0×6 |
| episode_001.jsonl | 200 | 199 | 199 | 0.00% | - |
| episode_002.jsonl | 200 | 199 | 193 | 3.02% | dim0×6 |

> The pipeline splits episodes at recording gaps. Retained timestamps can be unevenly spaced.
> Review flagged actions against the original recordings.
