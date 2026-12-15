import json
import math

import pytest

from pipeline.episode import gaps, load_dataset, load_episode
from pipeline.quality import process, resample


def row(t):
    return {'t': t, 'obs': [0], 'action': [0.]}


def save(path, frames):
    path.write_text(''.join(json.dumps(f) + '\n' for f in frames), encoding='utf8')
    return path


@pytest.mark.parametrize('second', [
    row(0), row(-1), row(math.nan), dict(row(1), action=[math.inf]),
    dict(row(1), obs=[math.nan]), dict(row(1), obs=[0., 1.]), dict(row(1), action=[]),
])
def test_bad_frame_has_line_number(tmp_path, second):
    with pytest.raises(ValueError, match='episode_000.jsonl:2'):
        load_episode(save(tmp_path/'episode_000.jsonl', [row(0), second]))


def test_episode_dimensions_must_match(tmp_path):
    save(tmp_path/'episode_000.jsonl', [row(0), row(1)])
    save(tmp_path/'episode_001.jsonl', [dict(row(i), action=[0, 1]) for i in range(2)])
    with pytest.raises(ValueError, match='inconsistent episode dimensions'):
        load_dataset(tmp_path)


def test_no_interpolation_across_long_gap():
    raw = [row(t) for t in (0., .1, .2, 1.2, 1.3, 1.4)]
    assert gaps(raw) == [(3, 1.)]
    grid, kept, _ = process(raw, 10., 6.)
    assert grid == kept
    assert not any(.2 < r['t'] < 1.2 for r in grid)


def test_no_extrapolated_endpoint():
    assert len(resample([row(0.), row(.16)], 10.)) == 2


def test_spike_with_zero_mad_keeps_time_hole():
    data = [row(t) for t in range(10)]
    data[4]['action'] = [5]
    _, kept, info = process(data, 1., 6.)
    assert info['removed'] == 2
    assert [r['t'] for r in kept] == [0, 1, 2, 3, 6, 7, 8, 9]


@pytest.mark.parametrize('hz', [0, -2, math.nan])
def test_invalid_rate(hz):
    with pytest.raises(ValueError):
        process([row(0), row(1)], hz, 6.)
