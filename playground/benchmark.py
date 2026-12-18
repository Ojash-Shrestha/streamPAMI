"""Record cumulative batch latencies and separate Python allocation peaks."""
import gc
import json
import platform
import tracemalloc
from pathlib import Path
from random import Random
from statistics import median
from time import perf_counter_ns

from build import factories

SITE = Path(__file__).parent / "site"
TRIALS = 21
MEMORY_TRIALS = 3


def run(create, batches, trace=False):
    samples = [0] * len(batches)
    if trace:
        tracemalloc.start()
    try:
        miner = create()
        total = 0
        for i, batch in enumerate(batches):
            if trace:
                miner.processBatch(batch)
                miner.queryPatterns()
                samples[i] = tracemalloc.get_traced_memory()[1]
            else:
                start = perf_counter_ns()
                miner.processBatch(batch)
                miner.queryPatterns()
                total += perf_counter_ns() - start
                samples[i] = total
        return samples
    finally:
        if trace:
            tracemalloc.stop()


def measure(batches, jobs):
    rng = Random(37)
    order = list(jobs)
    times = {n: [] for n in jobs}
    peaks = {n: [] for n in jobs}
    for create in jobs.values():
        run(create, batches)
    for trial in range(TRIALS + MEMORY_TRIALS):
        trace = trial >= TRIALS
        rng.shuffle(order)
        gc.collect()
        for name in order:
            (peaks if trace else times)[name].append(run(jobs[name], batches, trace))
    return {n: [list(map(median, zip(*times[n]))), list(map(median, zip(*peaks[n])))]
            for n in jobs}


def main():
    replays = json.loads((SITE / 'replays.js').read_text().split(' = ', 1)[1].rstrip(';\n'))
    data = dict(python=platform.python_version(), trials=TRIALS, memoryTrials=MEMORY_TRIALS,
                streams={})
    for title, stream in replays['streams'].items():
        results = data['streams'][title] = {}
        for key, frames in stream['runs'].items():
            pct, width = map(int, key.split('-'))
            jobs = {type(create()).__name__: create for create in factories(pct, width)}
            assert jobs.keys() == frames[0].keys()
            # These full-history miners have no sliding window parameter.
            common = {n: results[f'{pct}-2'][n] for n in ('FPStream', 'LossyCounting')
                      if width != 2}
            results[key] = {**common, **measure(stream['batches'], {
                n: create for n, create in jobs.items() if n not in common})}
        print(title, flush=True)
    (SITE / 'metrics.js').write_text('const METRICS = ' + json.dumps(
        data, separators=(',', ':')) + ';\n', encoding='utf-8')


if __name__ == '__main__':
    main()
