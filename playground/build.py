"""Generate small, reproducible browser replays with the real streamPAMI classes."""
import json
from pathlib import Path
from random import Random

from streamPAMI.frequentPattern.basic.DSTree import DSTree
from streamPAMI.frequentPattern.basic.FPStream import FPStream
from streamPAMI.frequentPattern.basic.LossyCounting import LossyCounting
from streamPAMI.frequentPattern.basic.MineSW import MineSW
from streamPAMI.frequentPattern.closed.CFIStream import CFIStream
from streamPAMI.frequentPattern.closed.Moment import Moment
from streamPAMI.frequentPattern.maximal.DSTreeMaximal import DSTreeMaximal

# Per-item counts for each of ten batches, in the same order as the item names.
SCENARIOS = {
    "Morning to evening": [
        [9, 8, 6, 7, 5, 3, 2, 3, 1, 2],
        [6, 7, 8, 5, 6, 4, 3, 1, 3, 2],
        [2, 3, 2, 4, 7, 8, 7, 9, 8, 6],
        [1, 2, 4, 3, 4, 6, 8, 7, 6, 9],
        [4, 3, 5, 6, 3, 2, 4, 5, 4, 3],
    ],
    "Weekend rush": [
        [4, 3, 5, 4, 3, 6, 5, 3, 4, 3],
        [3, 4, 2, 7, 9, 10, 8, 2, 4, 3],
        [6, 7, 5, 3, 2, 4, 3, 6, 7, 8],
        [4, 3, 2, 5, 7, 9, 7, 4, 2, 3],
        [1, 2, 1, 6, 8, 9, 8, 3, 2, 1],
    ],
    "Alternating demand": [
        [9, 7, 2, 1, 8, 9, 2, 1, 9, 8],
        [3, 6, 4, 2, 5, 7, 3, 2, 5, 7],
        [1, 2, 8, 9, 2, 1, 8, 9, 1, 2],
        [4, 3, 6, 7, 4, 3, 5, 6, 4, 3],
        [6, 4, 3, 5, 7, 6, 3, 4, 6, 4],
    ],
}
ITEMS = ["Coffee", "Bread", "Tea", "Rice", "Milk"]


def baskets(profile):
    rng = Random(17)
    for counts in zip(*profile):
        rows = [[] for _ in range(10)]
        for i, count in enumerate(counts):
            # Pair bread with coffee and rice with tea when possible.
            order = list(range(10))
            rng.shuffle(order)
            if i in (1, 3):
                order.sort(key=lambda j: ITEMS[i-1] not in rows[j])
            else:
                order.sort(key=lambda j: len(rows[j]))
            for j in order[:count]:
                rows[j].append(ITEMS[i])
        yield rows


def factories(percent, width):
    s = percent / 100
    return [
        lambda: DSTree(None, s, width, 10), lambda: MineSW(None, s, width, 10, r=0.75),
        lambda: FPStream(None, s, 0.1, 10), lambda: LossyCounting(None, s, 0.1, 10),
        lambda: Moment(None, s, width * 10, 10), lambda: CFIStream(None, s, width * 10, 10),
        lambda: DSTreeMaximal(None, s, width, 10),
    ]


def replay(batches, percent, width):
    miners = [create() for create in factories(percent, width)]
    result = []
    for batch in batches:
        frame = {}
        for miner in miners:
            miner.processBatch(batch)
            frame[type(miner).__name__] = {
                ' + '.join(key): value
                for key, value in sorted(miner.queryPatterns().items())
            }
        result.append(frame)
    return result


def generate():
    data = dict(items=ITEMS, streams={})
    for title, profile in SCENARIOS.items():
        batches = list(baskets(profile))
        runs = {f"{p}-{w}": replay(batches, p, w)
                for p in (25, 35, 50) for w in (2, 3, 4)}
        data["streams"][title] = dict(batches=batches, runs=runs)
    return data


if __name__ == "__main__":
    target = Path(__file__).parent / "site" / "replays.js"
    target.write_text("const REPLAYS = " + json.dumps(generate(), separators=(",", ":")) + ";\n",
                      encoding="utf-8")
