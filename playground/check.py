"""Independently count all possible itemsets and validate the published replay."""
import json
from itertools import combinations
from math import ceil
from pathlib import Path

from build import generate


def counts(rows):
    result = {}
    for row in rows:
        for size in range(1, len(row) + 1):
            for group in combinations(sorted(row), size):
                name = " + ".join(group)
                result[name] = result.get(name, 0) + 1
    return result


def reduced(patterns, closed):
    sets = {k: set(k.split(" + ")) for k in patterns}
    return {k: v for k, v in patterns.items()
            if not any(sets[k] < sets[j] and (not closed or patterns[j] == v)
                       for j in patterns)}


def check():
    data = generate()
    path = Path(__file__).parent / "site" / "replays.js"
    assert data == json.loads(path.read_text().split(" = ", 1)[1].rstrip(";\n"))
    metrics = json.loads(path.with_name("metrics.js").read_text().split(" = ", 1)[1].rstrip(";\n"))
    frames = 0
    for title, stream in data["streams"].items():
        for key, replay in stream["runs"].items():
            pct, width = map(int, key.split("-"))
            measured = metrics["streams"][title][key]
            assert measured.keys() == replay[0].keys()
            for elapsed, peak in measured.values():
                assert len(elapsed) == len(peak) == len(replay)
                assert elapsed[0] > 0 and peak[0] > 0
                assert all(a < b for a, b in zip(elapsed, elapsed[1:]))
                assert peak == sorted(peak)
            for i, frame in enumerate(replay, 1):
                history = sum(stream["batches"][:i], [])
                recent = history[-10 * width:]
                exact = counts(recent)
                frequent = {k: v for k, v in exact.items() if 100*v >= pct*len(recent)}
                fixed = {k: v for k, v in exact.items() if v >= ceil(pct/100*(10*width))}
                assert frame["DSTree"] == frequent
                assert frame["Moment"] == reduced(fixed, True)
                assert frame["CFIStream"] == reduced(frequent, True)
                assert frame["DSTreeMaximal"] == reduced(frequent, False)
                assert all(0 < v <= exact[k] for k, v in frame["MineSW"].items())
                full = counts(history)
                for name in ("FPStream", "LossyCounting"):
                    assert all(0 < v <= full[k] for k, v in frame[name].items())
                frames += 1
    print(f"Checked {frames} frames")


if __name__ == "__main__":
    check()
