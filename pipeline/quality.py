"""Resample continuous segments and screen action spikes before review."""
from __future__ import annotations

import argparse
import json
import math
import statistics
from pathlib import Path


if __package__:
    from .episode import load_dataset, load_episode, gaps
else:
    from episode import load_dataset, load_episode, gaps


def scaled_mad(values: list[float]) -> float:
    """Median absolute deviation scaled to be comparable with a std dev."""
    if len(values) < 2:
        return 0.0
    med = statistics.median(values)
    return 1.4826 * statistics.median(abs(v - med) for v in values)


def resample(frames: list[dict], target_hz: float) -> list[dict]:
    """Linear-interpolate obs/action onto a uniform grid."""
    if not math.isfinite(target_hz) or target_hz <= 0:
        raise ValueError('target_hz must be positive')
    if len(frames) < 2:
        return frames[:]
    keys = ('obs', 'action')
    t0, t1 = frames[0]['t'], frames[-1]['t']
    n = math.floor((t1 - t0) * target_hz + 1e-9) + 1
    grid = [min(t1, t0 + i / target_hz) for i in range(n)]

    out, j = [], 0
    for t in grid:
        while j < len(frames) - 2 and frames[j + 1]['t'] < t:
            j += 1
        a, b = frames[j], frames[j + 1]
        span = b['t'] - a['t']
        w = 0.0 if span <= 0 else min(1.0, max(0.0, (t - a['t']) / span))
        row = {'t': t}
        for key in keys:
            row[key] = [round(av + (bv - av) * w, 6) for av, bv in zip(a[key], b[key])]
        out.append(row)
    return out


def drop_outliers(frames: list[dict], k: float) -> tuple[list[dict], dict]:
    """Flag frames whose action first-difference exceeds median + k * scaled MAD."""
    if len(frames) < 3:
        return frames, {'removed': 0, 'dims': {}}

    dims = len(frames[0]['action'])
    diffs = [[abs(frames[i]['action'][d] - frames[i - 1]['action'][d]) for d in range(dims)]
             for i in range(1, len(frames))]
    thresholds = []
    for d in range(dims):
        column = [row[d] for row in diffs]
        mad = scaled_mad(column)
        thresholds.append(statistics.median(column) + k * mad)

    keep, removed_per_dim = [], {d: 0 for d in range(dims)}
    keep.append(frames[0])
    for i in range(1, len(frames)):
        row = diffs[i - 1]
        hit = [d for d in range(dims) if row[d] > thresholds[d]]
        if hit:
            for d in hit:
                removed_per_dim[d] += 1
        else:
            keep.append(frames[i])

    return keep, {
        'removed': len(frames) - len(keep),
        'dims': {f'dim{d}': n for d, n in removed_per_dim.items() if n},
    }


def process(frames, target_hz, k):
    # Never interpolate across a detected recording gap.
    if not math.isfinite(k) or k <= 0:
        raise ValueError('k must be positive')
    boundaries = [0] + [i for i, _ in gaps(frames)] + [len(frames)]
    grid, kept, counts = [], [], {}
    for left, right in zip(boundaries, boundaries[1:]):
        segment = resample(frames[left:right], target_hz)
        valid, info = drop_outliers(segment, k)
        grid.extend(segment)
        kept.extend(valid)
        for d, n in info['dims'].items():
            counts[d] = counts.get(d, 0) + n
    return grid, kept, {'removed': len(grid) - len(kept), 'dims': counts}


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument('--data', default='data')
    ap.add_argument('--out', default='clean')
    ap.add_argument('--report', default='reports/quality.md')
    ap.add_argument('--target-hz', type=float, default=30.0)
    ap.add_argument('--k', type=float, default=6.0, help='MAD multiplier')
    ap.add_argument('--synthetic', action='store_true', help='label synthetic input in the report')
    args = ap.parse_args()

    out_dir = Path(args.out)
    out_dir.mkdir(parents=True, exist_ok=True)

    rows, total_in, total_out, total_removed = [], 0, 0, 0
    if Path(args.data).resolve() == out_dir.resolve():
        raise ValueError('output must differ from input')
    for path, frames in load_dataset(Path(args.data)).items():
        resampled, kept, info = process(frames, args.target_hz, args.k)
        with open(out_dir / path.name, 'w', encoding='utf-8', newline='\n') as fh:
            for frame in kept:
                fh.write(json.dumps(frame, ensure_ascii=False) + '\n')

        rate = info['removed'] / len(resampled) if resampled else 0.0
        total_in += len(resampled)
        total_out += len(kept)
        total_removed += info['removed']
        rows.append((path.name, len(frames), len(resampled), len(kept), rate, info['dims']))

    overall = total_removed / total_in if total_in else 0.0
    lines = [
        '# Quality report',
        '',
        f'- Target rate of {args.target_hz:g} Hz',
        f'- Remove frames with an absolute action difference above the median + {args.k:g} × scaled MAD for that dimension and segment.',
        f'- {total_in:,} resampled frames, {total_out:,} retained, '
        f'{total_removed:,} removed ({overall * 100:.2f}%)',
        '',
        '| Episode | Input | Resampled | Retained | Removed (%) | Flags by dimension |',
        '| --- | --- | --- | --- | --- | --- |',
    ]
    for name, raw, resampled_n, kept_n, rate, dims in rows:
        dims_text = ', '.join(f'{d}×{n}' for d, n in dims.items()) or '-'
        lines.append(f'| {name} | {raw} | {resampled_n} | {kept_n} | {rate * 100:.2f}% | {dims_text} |')
    lines += [
        '',
        '> The pipeline splits episodes at recording gaps. Retained timestamps can be unevenly spaced.',
        '> Review flagged actions against the original recordings.',
    ]

    if args.synthetic:
        lines[2:2] = ['> This report uses synthetic episodes.', '']
    report = Path(args.report)
    report.parent.mkdir(parents=True, exist_ok=True)
    report.write_text('\n'.join(lines) + '\n', encoding='utf-8')
    print(f'kept {total_out:,} / {total_in:,} frames (removed {overall * 100:.2f}%)')
    print(f'wrote {report} and {out_dir}/')


if __name__ == '__main__':
    main()
