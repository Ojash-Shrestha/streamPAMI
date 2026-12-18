"""Check the live closed-set state against exhaustive itemset counting."""
from fractions import Fraction
from itertools import combinations, product
from random import Random

import pandas as pd
import pytest

from tests.bruteForce import supports
from streamPAMI.frequentPattern.closed.CFIStream import CFIStream


def oracle(rows, minimum):
    counts = supports([rows], 0, 1)
    return {x: count for x, count in counts.items()
            if count >= Fraction(str(minimum)) * len(rows)
            and not any(set(x) < set(y) and count == other
                        for y, other in counts.items())}


def test_paper_figure_one_and_expiration():
    miner = CFIStream(None, 0.5, 4)
    miner.processBatch([list(row) for row in ("CD", "AB", "ABC", "ABC")])
    assert miner.queryPatterns() == {("C",): 3, ("A", "B"): 3, ("A", "B", "C"): 2}
    assert miner.queryPatterns(0.25)[("C", "D")] == 1
    miner.processBatch([["A", "B"]])
    assert miner.queryPatterns() == {("A", "B"): 4, ("A", "B", "C"): 2}
    assert "D" not in miner._index


def test_all_three_item_windows():
    # Every ordered transition from a three-row window, including empty rows.
    rows = [list(x) for k in range(4) for x in combinations("abc", k)]
    for indices in product(range(8), repeat=4):
        stream = [rows[i] for i in indices]
        miner = CFIStream(None, 0.1, 3)
        miner.processBatch(stream)
        assert miner.queryPatterns() == oracle(stream[-3:], 0.1)


@pytest.mark.parametrize("size", [1, 2, 7, 15])
def test_uneven_batches_and_thresholds(size):
    rng = Random(17)
    miner = CFIStream(None, 0.4, size)
    window = []
    for _ in range(45):
        batch = [rng.choices("abcdef", k=rng.randrange(7))
                 for _ in range(rng.randint(1, 8))]
        miner.processBatch(batch)
        window = (window + batch)[-size:]
        for threshold in (0.01, 0.4, 1):
            assert miner.queryPatterns(threshold) == oracle(window, threshold)
        assert miner.queryPatterns() == oracle(window, 0.4)


def test_replay_and_output(tmp_path):
    path = tmp_path / "input.txt"
    path.write_text("z\na,a,b\n\na,b\nb\n", encoding="utf-8")
    miner = CFIStream(path, 0.5, 3, batchSize=3, sep=",").mine()
    expected = {("a", "b"): 2, ("b",): 3}
    assert miner.getPatterns() == expected
    miner.processBatch([[], [], []])
    assert miner.queryPatterns() == {}
    assert miner.mine().getPatterns() == expected
    output = tmp_path / "output.txt"
    miner.save(output)
    assert set(output.read_text().splitlines()) == {"a,b:2", "b:3"}
    assert len(miner.getPatternsAsDataFrame()) == 2


def test_decimal_boundary_empty_and_duplicate_items():
    frame = pd.DataFrame({"Transactions": [["a", "a", " "]] * 7 + [[]] * 93})
    miner = CFIStream(frame, 0.07, 100).mine()
    assert miner.getPatterns() == {("a",): 7}
    assert miner.queryPatterns(0.071) == {}


def test_wide_rows_without_subset_enumeration():
    row = [str(i) for i in range(200)]
    miner = CFIStream(None, 1, 2)
    miner.processBatch([row, row[:-1]])
    assert miner.queryPatterns() == {tuple(sorted(row[:-1])): 2}


@pytest.mark.parametrize("bad", [True, 0, -1, 1.1, float("nan"), "1"])
def test_validation(bad):
    for key in ("minSup", "windowSize", "batchSize"):
        options = dict(minSup=0.5, windowSize=2, batchSize=1)
        options[key] = bad
        with pytest.raises(ValueError):
            CFIStream(None, **options)
    miner = CFIStream(None, 0.5, 2)
    with pytest.raises(ValueError):
        miner.queryPatterns(bad)
    with pytest.raises(ValueError):
        miner.processBatch([])
    with pytest.raises(TypeError):
        miner.processBatch([["a"], "invalid"])
    assert miner.queryPatterns() == {}
