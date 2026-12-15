"""Profile a directory of demonstration episodes and write a dataset card.

Answers, in numbers: how many episodes, how long, at what rate, what does the
action space look like, and how often did the recorder drop frames.

    python pipeline/profile.py --data data
"""

from __future__ import annotations

import argparse
import statistics
from pathlib import Path


if __package__:
    from .episode import load_dataset, load_episode, gaps
else:
    from episode import load_dataset, load_episode, gaps


def percentile(values: list[float], p: float) -> float:
    if not values:
        return 0.0
    ordered = sorted(values)
    if len(ordered) == 1:
        return float(ordered[0])
    rank = (len(ordered) - 1) * (p / 100.0)
    lo = int(rank)
    hi = min(lo + 1, len(ordered) - 1)
    return float(ordered[lo] * (1 - (rank - lo)) + ordered[hi] * (rank - lo))


def describe_action(episodes: list[list[dict]]) -> list[dict]:
    if not episodes:
        return []
    dims = len(episodes[0][0]['action'])
    stats = []
    for dim in range(dims):
        values = [f['action'][dim] for ep in episodes for f in ep]
        mean = statistics.fmean(values)
        std = statistics.pstdev(values) if len(values) > 1 else 0.0
        stats.append({
            'dim': dim,
            'mean': round(mean, 4),
            'std': round(std, 4),
            'min': round(min(values), 4),
            'max': round(max(values), 4),
        })
    return stats


def analyse(data_dir: Path) -> dict:
    episodes = load_dataset(data_dir)
    durations, dts, events = [], [], []
    total_frames = 0
    for path, ep in episodes.items():
        for i, dt in gaps(ep):
            events.append((path.name, i, ep[i-1]['t'], ep[i]['t'], dt))
        ts = [f['t'] for f in ep]
        durations.append(ts[-1] - ts[0])
        total_frames += len(ep)
        dts.extend(b - a for a, b in zip(ts, ts[1:]))

    median_dt = statistics.median(dts) if dts else 0.0
    return {
        'episodes': len(episodes),
        'frames': total_frames,
        'total_duration_s': round(sum(durations), 2),
        'duration_mean_s': round(statistics.fmean(durations), 2) if durations else 0.0,
        'hz_median': round(1.0 / median_dt, 1) if median_dt else 0.0,
        'dt_p50_ms': round(percentile(dts, 50) * 1e3, 1),
        'dt_p99_ms': round(percentile(dts, 99) * 1e3, 1),
        'gaps': len(events),
        'events': events,
        'action_stats': describe_action(list(episodes.values())),
    }


def to_markdown(info: dict) -> str:
    lines = [
        '# Dataset profile / 数据画像',
        '',
        '| 指标 | 值 |',
        '| --- | --- |',
        f"| episode 数 | {info['episodes']} |",
        f"| 总帧数 | {info['frames']:,} |",
        f"| 总时长 | {info['total_duration_s']:.1f} s |",
        f"| 单条平均时长 | {info['duration_mean_s']:.1f} s |",
        f"| 采样频率（中位数） | {info['hz_median']:.1f} Hz |",
        f"| dt P50 / P99 | {info['dt_p50_ms']:.1f} / {info['dt_p99_ms']:.1f} ms |",
        f"| 长间隔（dt > 2.5×单条中位数） | {info['gaps']} |",
        '',
        '## 动作分布 / action statistics',
        '',
        '| dim | mean | std | min | max |',
        '| --- | --- | --- | --- | --- |',
    ]
    for s in info['action_stats']:
        lines.append(
            f"| {s['dim']} | {s['mean']:.4f} | {s['std']:.4f} | {s['min']:.4f} | {s['max']:.4f} |"
        )
    if info['events']:
        lines.extend(['', '## 长间隔定位（帧号从 0 开始）', ''])
        for name, index, start, end, dt in info['events']:
            lines.append(f'- {name} 帧 {index-1} → {index}，{start:.4f}–{end:.4f} s，相隔 {dt*1000:.1f} ms')
    lines.extend(['', '长间隔提示采样时间异常，无法单凭时间戳确认丢帧数量。'])
    return '\n'.join(lines)


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument('--data', default='data')
    ap.add_argument('--out', default='reports/profile.md')
    ap.add_argument('--synthetic', action='store_true', help='label synthetic input in the report')
    args = ap.parse_args()

    info = analyse(Path(args.data))
    text = to_markdown(info)
    if args.synthetic:
        text = text.replace('\n', '\n\n> 本报告使用合成轨迹。\n', 1)
    out = Path(args.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(text + '\n', encoding='utf-8')

    print(f"episodes={info['episodes']} frames={info['frames']} "
          f"duration={info['total_duration_s']:.1f}s hz={info['hz_median']:.1f} "
          f"gaps={info['gaps']}")
    print(f'wrote {out}')


if __name__ == '__main__':
    main()
