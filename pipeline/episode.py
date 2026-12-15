"""Shared checks for one numeric JSONL demonstration."""
import json
import math
from pathlib import Path
from statistics import median


def finite(value):
    return type(value) in (int, float) and math.isfinite(value)


def load_episode(path: Path) -> list[dict]:
    frames = []
    with path.open(encoding='utf8') as f:
        for i, line in enumerate(f, 1):
            if not line.strip():
                continue
            location = f'{path.name}:{i}'
            try:
                row = json.loads(line)
            except json.JSONDecodeError as exc:
                raise ValueError(f'{location} invalid JSON') from exc
            if not isinstance(row, dict) or not finite(row.get('t')):
                raise ValueError(f'{location} invalid timestamp')
            if frames and row['t'] <= frames[-1]['t']:
                raise ValueError(f'{location} timestamps must increase strictly')
            for key in ('obs', 'action'):
                values = row.get(key)
                if not isinstance(values, list) or not values or not all(map(finite, values)):
                    raise ValueError(f'{location} {key} must be a nonempty finite vector')
                if frames and len(values) != len(frames[0][key]):
                    raise ValueError(f'{location} inconsistent {key} dimensions')
            frames.append(row)
    if len(frames) < 2:
        raise ValueError(f'{path.name} needs at least two frames')
    return frames


def load_dataset(folder):
    episodes = {}
    shape = None
    for path in sorted(folder.glob('episode_*.jsonl')):
        rows = load_episode(path)
        current = tuple(len(rows[0][k]) for k in ('obs', 'action'))
        if shape and current != shape:
            raise ValueError(f'{path.name} inconsistent episode dimensions')
        episodes[path] = rows
        shape = current
    if not episodes:
        raise ValueError(f'no episode_*.jsonl files in {folder}')
    return episodes


def gaps(frames):
    """Return the index after each unusual interval with its duration in seconds."""
    intervals = [b['t'] - a['t'] for a, b in zip(frames, frames[1:])]
    if not intervals:
        return []
    limit = 2.5 * median(intervals)
    return [(i, dt) for i, dt in enumerate(intervals, 1) if dt > limit]
