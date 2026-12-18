"""MineSW paper example, exact safety oracle and independent history model."""
from fractions import Fraction
from itertools import combinations
from math import ceil
from random import Random

import pandas as pd
import pytest

from streamPAMI.frequentPattern.basic.MineSW import MineSW
from tests.bruteForce import supports


def test_table_two_progressive_thresholds_and_first_slide():
    miner = MineSW(None, 0.01, windowSize=10, batchSize=2000, r=0.1)
    ab = [3, 1, 2, 3, 2, 1, 4, 7, 11, 19, 21]
    cd = [3, 11, 20, 29, 11, 8, 17, 28, 37, 41, 39]
    for i, (a, c) in enumerate(zip(ab, cd)):
        miner.processBatch([["a", "b"]] * a + [["c", "d"]] * c + [[]] * (2000-a-c))
        if i >= 9:
            assert miner._thresholds()[1:] == [2, 8, 17, 30, 46, 66, 90, 117, 148, 182]
            assert miner.queryPatterns()[("c", "d")] == (205 if i == 9 else 241)
            assert miner._root.children["a"].children["b"].support == (41 if i == 9 else 62)


def reference(batches, width, sigma, rate):
    """Recompute retained contributions from raw batch counts, without a trie."""
    sigma, rate = Fraction(str(sigma)), Fraction(str(rate))
    history = []
    starts = {}
    for t, batch in enumerate(batches):
        start = max(0, t + 1 - width)
        counts = supports([batch], 0, 1)
        history.append({p: n for p, n in counts.items() if n >= rate * sigma * len(batch)})
        if start:
            for p, birth in list(starts.items()):
                if birth < start and p in history[start-1]:
                    if not any(p in h for h in history[start:t]):
                        del starts[p]
                    else:
                        starts[p] = start
        kept = {}
        for p in sorted(starts.keys() | history[t].keys(), key=len):
            if len(p) > 1 and any(q not in kept for q in combinations(p, len(p)-1)):
                continue
            birth = starts.get(p, t)
            left = max(start, birth)
            count = sum(h.get(p, 0) for h in history[left:])
            mass = sum(map(len, batches[left:t+1]))
            if count >= sigma * mass * (rate + (1-rate) * (t-left) / width):
                kept[p] = count
        starts = {p: starts.get(p, t) for p in kept}
        minimum = sigma * sum(map(len, batches[start:t+1]))
        yield {p: count for p, count in kept.items() if count >= minimum}


@pytest.mark.parametrize("width", [1, 2, 5])
@pytest.mark.parametrize("rate", [0, 0.1, 0.6, 1])
def test_after_every_batch(width, rate):
    rng = Random(913)
    batches = [[rng.choices("abcd" if t < 30 else "bcde", k=rng.randrange(6))
                for _ in range(rng.randint(1, 16))] for t in range(60)]
    miner = MineSW(None, 0.4, width, 8, r=rate)
    for t, expected in enumerate(reference(batches, width, 0.4, rate)):
        miner.processBatch(batches[t])
        actual = miner.queryPatterns()
        assert actual == expected
        window = batches[max(0, t+1-width):t+1]
        exact = supports(window, 0, len(window))
        cutoff = ceil(Fraction(2, 5) * sum(map(len, window)))
        assert all(cutoff <= n <= exact[p] for p, n in actual.items())
        if width == 1:
            assert actual == {p: n for p, n in exact.items() if n >= cutoff}


def test_discarded_support_can_hide_a_frequent_itemset():
    miner = MineSW(None, 0.5, 2, 10, r=0.5)
    miner.processBatch([["a"]] * 2 + [[]] * 8)
    miner.processBatch([["a"]] * 8 + [[]] * 2)
    assert miner.queryPatterns() == {}  # True count 10, retained count 8.
    miner.processBatch([["a"]] * 10)
    assert miner.queryPatterns() == {("a",): 18}


def test_partial_batch_replay_and_snapshots(tmp_path):
    path = tmp_path / "data.txt"
    path.write_text("old\nold\na,a,b\n\na\nb\n", encoding="utf-8")
    miner = MineSW(path, 0.5, 2, 2, sep=",").mine()
    expected = {("a",): 2, ("b",): 2}
    assert miner.getPatterns() == expected
    miner.processBatch([[], []])
    assert miner.queryPatterns() == {}
    assert miner.getPatterns() == expected
    assert miner.mine().getPatterns() == expected
    output = tmp_path / "output.txt"
    miner.save(output)
    assert sorted(output.read_text().splitlines()) == ["a:2", "b:2"]


def test_decimal_boundary_and_validation_before_expiration():
    df = pd.DataFrame({"Transactions": [["x", "x", " "]] * 7 + [[]] * 93})
    miner = MineSW(df, 0.07, 1, 100, r=1)
    assert miner.queryPatterns() == {}
    assert miner.mine().getPatterns() == {("x",): 7}
    for bad, error in [([], ValueError), (None, TypeError), ([["x"], "bad"], TypeError)]:
        with pytest.raises(error):
            miner.processBatch(bad)
        assert miner.queryPatterns() == {("x",): 7}


@pytest.mark.parametrize("field,values", [
    ("windowSize", [False, 0, -1, 1.5]), ("batchSize", [True, 0, -2, 2.5]),
    ("minSup", [False, 0, -1, 1.1, float("nan")]),
    ("r", [True, -0.1, 1.1, float("inf"), "0.2"]),
])
def test_invalid_parameters(field, values):
    for value in values:
        options = dict(minSup=0.4, windowSize=2, batchSize=2, r=0.3)
        options[field] = value
        with pytest.raises(ValueError):
            MineSW(None, **options)
