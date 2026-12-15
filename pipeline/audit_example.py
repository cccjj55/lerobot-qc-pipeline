"""Replay the synthetic example independently of any private dataset."""
import json
from pathlib import Path
from random import Random

from .episode import gaps
from .make_synthetic import make_episode
from .quality import process


def main():
    import matplotlib
    matplotlib.use('Agg')
    import matplotlib.pyplot as plt

    rng = Random(7)
    cases = []
    for episode in range(3):
        raw = make_episode(episode, 200, rng)
        grid, kept, info = process(raw, 30, 6)
        kept_times = {f['t'] for f in kept}
        flagged = [f for f in grid if f['t'] not in kept_times]
        cases.append(dict(episode=episode, gaps=gaps(raw), raw=len(raw), grid=len(grid),
                          kept=len(kept), flags=flagged, dimensions=info['dims']))
        if episode == 0:
            frames, candidates = raw, flagged
    target = Path('reports')
    target.mkdir(exist_ok=True)
    result = dict(synthetic=True, seed=7, target_hz=30, k=6, cases=cases)
    (target / 'flags.json').write_text(json.dumps(result, indent=2)+'\n', encoding='utf8')

    blue, green, red, grey = '#19344c', '#00796f', '#c44c2e', '#59758e'
    fig = plt.figure(figsize=(12.5, 5.6), facecolor='#f6f9fc')
    fig.text(.055, .885, 'What happened between frames 161 and 162?',
             fontsize=23, color=blue, weight='bold')
    fig.text(.055, .806, 'SYNTHETIC DEMONSTRATION    /    episode 000    /    200 input frames    /    seed 7',
             fontsize=12, color=grey)
    timing, action = [fig.add_axes([.085, y, .875, .265]) for y in (.47, .12)]
    stamps = [r['t'] for r in frames]
    intervals = [1000*(b-a) for a,b in zip(stamps, stamps[1:])]
    index, dt = gaps(frames)[0]
    start, end = stamps[index-1:index+1]
    for ax in (timing, action):
        ax.set(xlim=(0, stamps[-1]+.15), facecolor='white')
        ax.axvspan(start, end, color='#ffe3cc')
        ax.grid(axis='x', color='#e4eaf0')
        ax.tick_params(labelsize=11, length=0, colors=grey)
        for spine in ax.spines.values():
            spine.set_visible(False)
    timing.scatter(stamps[1:], intervals, s=12, color=blue)
    timing.scatter([end], [dt*1000], color=red, s=50)
    timing.set(ylim=(0, 500), yticks=[0,200,400])
    timing.set_ylabel('Interval (ms)', color=blue, fontsize=12)
    timing.text(start-.10, 385, f'{dt*1000:.1f} ms  /  split here', ha='right', color=red,
                weight='bold', fontsize=14)
    action.set_ylabel('Action [0]', color=blue, fontsize=12)
    action.set_xlabel('Time (s)', color=blue, fontsize=12)
    for segment in (frames[:index],frames[index:]):
        action.plot([r['t'] for r in segment], [r['action'][0] for r in segment], lw=2, color=green)
    action.scatter([r['t'] for r in candidates], [r['action'][0] for r in candidates],
                   s=50, color=red, edgecolor='white', zorder=3)
    action.text(.15, 1.48, 'Raw action', color=green, fontsize=13, weight='bold')
    action.text(.15, 1.11, f'{len(candidates)} flags on 30 Hz grid', color=red, fontsize=13, weight='bold')
    action.set_ylim(-.45, 1.95)
    fig.savefig(target / 'episode_audit.png', dpi=125)
    plt.close(fig)


if __name__ == '__main__':
    main()
