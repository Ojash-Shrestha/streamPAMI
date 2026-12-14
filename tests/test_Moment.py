"""Check Moment's output and the maintained CET independently of its updates."""
from collections import defaultdict
from fractions import Fraction
from math import ceil
import random

import pandas as pd
import pytest

from streamPAMI.frequentPattern.closed.Moment import Moment
from tests.bruteForce import supports


PAPER = [list(items) for items in ("CD", "AB", "ABC", "ABC", "ACD", "BC")]


def _patterns(**counts):
    return {tuple(items): count for items, count in counts.items()}


def test_paper_windows_and_node_types():
    miner = Moment(None, 0.5, 4, 1)
    for transaction in PAPER[:4]:
        miner.processBatch([transaction])
    assert miner.queryPatterns() == _patterns(C=3, AB=3, ABC=2)
    # Fig. 2 shows the entire CET, including the two kinds of gateway.
    assert {"".join(n.items): n.kind for n in _nodes(miner._root)} == {
        "D": "INFREQUENT", "B": "UNPROMISING", "AC": "UNPROMISING",
        "A": "INTERMEDIATE", "C": "CLOSED", "AB": "CLOSED", "ABC": "CLOSED",
    }
    miner.processBatch([PAPER[4]])
    assert miner.queryPatterns() == _patterns(A=4, AB=3, AC=3, ABC=2)
    miner.processBatch([PAPER[5]])
    assert miner.queryPatterns() == _patterns(C=4, AC=3, BC=3, ABC=2)


def test_paper_addition_and_separate_deletions():
    miner = Moment(None, 0.5, 4, 4)
    miner.processBatch(PAPER[:4])
    # Fig. 5 temporarily holds five transactions with the same threshold.
    miner._add_transaction(frozenset(PAPER[4]))
    assert miner.queryPatterns() == _patterns(A=4, C=4, AB=3, AC=3, CD=2, ABC=2)
    miner._delete_oldest()  # Fig. 7, tids 2-5
    assert miner.queryPatterns() == _patterns(A=4, AB=3, AC=3, ABC=2)
    assert "D" not in miner._root.children["A"].children
    miner._delete_oldest()  # Fig. 8, tids 3-5
    assert miner.queryPatterns() == _patterns(AC=3, ABC=2)


def _nodes(parent):
    for child in parent.children.values():
        yield child
        yield from _nodes(child)


def _oracle(window, threshold):
    counts = supports([window], 0, 1)
    frequent = {items: set(items) for items, count in counts.items() if count >= threshold}
    closed = {items: counts[items] for items, group in frequent.items()
              if not any(group < other and counts[items] == counts[key]
                         for key, other in frequent.items())}
    return counts, closed


def _check_cet(miner, window, first_tid, threshold, counts, closed, context):
    rows = [(tid, frozenset(items)) for tid, items in enumerate(window, first_tid)]
    assert list(miner._window) == rows, context
    assert miner._root.key == (len(rows), sum(tid for tid, _ in rows)), context
    nodes = {node.items: node for node in _nodes(miner._root)}
    assert set(closed) <= nodes.keys(), context
    expected_hash = defaultdict(set)
    # The root contains precisely the distinct items still in the window.
    assert list(miner._root.children) == sorted(set().union(*window)), context
    for items, node in nodes.items():
        message = f"{context}, items={items}"
        assert items == tuple(sorted(set(items))), message
        matching = [tid for tid, row in rows if row.issuperset(items)]
        assert node.support == len(matching) == counts.get(items, 0), message
        assert node.tid_sum == sum(matching), message
        if node.support < threshold:
            kind = "INFREQUENT"
        elif any(key < items and set(items) < set(key) and support == len(matching)
                 for key, support in closed.items()):
            kind = "UNPROMISING"
        elif items in closed:
            kind = "CLOSED"
            expected_hash[len(matching), sum(matching)].add(node)
        else:
            kind = "INTERMEDIATE"
            assert any(key[:-1] == items and count == len(matching)
                       for key, count in counts.items()), message
        assert node.kind == kind, (message, node.kind, kind)

        # By Sec. 3.1 a promising prefix joins every frequent right sibling,
        # even when the join itself has zero support. Gateways are leaves.
        extensions = []
        if kind in ("INTERMEDIATE", "CLOSED"):
            extensions = sorted(key[-1] for key, count in counts.items()
                                if key[:-1] == items[:-1] and key > items and count >= threshold)
        assert list(node.children) == extensions, message
        for item, child in node.children.items():
            assert child.items == items + (item,), message
    assert miner._closed.keys() == expected_hash.keys(), context
    for key, bucket in miner._closed.items():
        assert len(bucket) == len(expected_hash[key]) and set(bucket) == expected_hash[key], context


def _random_batches(seed):
    rng = random.Random(seed)
    items = list("abcdefgh"[:rng.randint(3, 8)])
    hot = []
    remaining = rng.randint(20, 40)
    while remaining:
        batch = []
        for _ in range(min(remaining, rng.randint(1, 5))):
            if seed >= 150 and (not hot or rng.random() < 0.2):
                hot = rng.sample(items, rng.randint(2, min(4, len(items))))
            if hot and rng.random() < 0.7:
                others = [item for item in items if item not in hot]
                transaction = hot + rng.sample(others, rng.randint(0, min(6 - len(hot), len(others))))
            else:
                transaction = rng.sample(items, rng.randint(0, min(6, len(items))))
            batch.append(transaction)
        remaining -= len(batch)
        yield batch


@pytest.mark.slow
def test_random_stream_closed_sets_and_cet():
    sizes = (1, 2, 3, 5, 8, 13)
    fractions = (0.1, 0.25, 1/3, 0.5, 0.75, 0.9)
    for seed in range(300):
        size = sizes[seed % len(sizes)]
        minimum = fractions[(seed // len(sizes)) % len(fractions)]
        threshold = ceil(Fraction(str(minimum)) * size)
        miner = Moment(None, minimum, size, 5)
        history = []
        for number, batch in enumerate(_random_batches(seed), 1):
            history.extend(batch)
            miner.processBatch(batch)
            window = history[-size:]
            context = f"seed={seed}, batch={number}, N={size}, minSup={minimum}"
            counts, closed = _oracle(window, threshold)
            assert miner.getWindowLength() == len(window), context
            assert miner.getMinSupCount() == threshold, context
            assert miner.queryPatterns() == closed, context
            _check_cet(miner, window, len(history) - len(window) + 1,
                       threshold, counts, closed, context)


@pytest.mark.parametrize("minimum,size,count", [
    (0.3, 10, 3), (0.07, 100, 7), (1/3, 3, 1), (0.25, 5, 2), (0.9, 1, 1),
])
def test_fixed_threshold_and_inclusive_warm_up(minimum, size, count):
    miner = Moment(None, minimum, size, 1)
    assert miner.getMinSupCount() == count
    assert miner.getWindowLength() == 0 and miner.queryPatterns() == {}
    for _ in range(count - 1):
        miner.processBatch([["a"]])
        assert miner.getMinSupCount() == count
        assert miner.queryPatterns() == {}
    miner.processBatch([["a"]])
    assert miner.queryPatterns() == {("a",): count}


def test_duplicates_empty_transactions_and_new_items():
    miner = Moment(None, 0.5, 2, 3)
    miner.processBatch([["z", "a", "z"], ["a"], []])
    assert miner.getWindowLength() == 2
    assert miner.queryPatterns() == {("a",): 1}
    miner.processBatch([[]])
    assert miner.queryPatterns() == {}
    assert miner._root.children == {} and miner._tids == {}
    miner.processBatch([["z", "a", "a"]])
    assert miner.queryPatterns() == {("a", "z"): 1}
    assert miner.getPatterns() == {}
    with pytest.raises(TypeError):
        miner.queryPatterns(0, 1)
    with pytest.raises(TypeError):
        miner.queryPatterns(minSup=0.3)


def test_deletion_removes_joins_at_every_level():
    miner = Moment(None, 0.5, 1, 1)
    miner.processBatch([list("ABC")])
    miner.processBatch([list("AB")])
    # C expires, so AC is pruned and can no longer supply the join ABC.
    assert miner.queryPatterns() == _patterns(AB=1)
    assert {node.items for node in _nodes(miner._root)} == {("A",), ("B",), ("A", "B")}


def test_equal_tid_sums_do_not_imply_containment():
    miner = Moment(None, 0.5, 4, 4)
    miner.processBatch([["a", "b"], ["c"], ["c"], ["b", "a"]])
    assert miner.queryPatterns() == _patterns(ab=2, c=2)
    assert len(miner._closed[2, 5]) == 2


def test_validation():
    for value in (0, 1, -0.1, 1.1, True, False, "0.5", None, float("nan"), float("inf")):
        with pytest.raises(ValueError, match="minSup"):
            Moment(None, value, 2, 2)
    for value in (0, -1, True, 1.5, "2", None):
        with pytest.raises(ValueError, match="windowSize"):
            Moment(None, 0.5, value, 2)
        with pytest.raises(ValueError, match="batchSize"):
            Moment(None, 0.5, 2, value)
    miner = Moment(None, 0.5, 2, 2)
    with pytest.raises(TypeError):
        miner.processBatch(None)
    with pytest.raises(ValueError):
        miner.processBatch([])


def test_file_replay_and_outputs(tmp_path, capsys):
    source = tmp_path / "input.txt"
    source.write_text("x\n\nb;a\na;b\n\na\n\n", encoding="utf-8")
    miner = Moment(source, 0.5, 3, 3, sep=";")
    assert miner.mine() is miner  # Final replay batch has one transaction.
    assert miner.getPatterns() == _patterns(a=3, ab=2)
    assert miner.getWindowLength() == 3
    frame = miner.getPatternsAsDataFrame().sort_values("Patterns").reset_index(drop=True)
    pd.testing.assert_frame_equal(frame, pd.DataFrame({"Patterns": ["a", "a;b"], "Support": [3, 2]}))
    output = tmp_path / "patterns.txt"
    miner.save(output)
    assert sorted(output.read_text(encoding="utf-8").splitlines()) == ["a:3", "a;b:2"]
    miner.printResults()
    assert "Total number of patterns: 2" in capsys.readouterr().out
    assert miner.getRuntime() >= 0 and miner.getMemoryUSS() >= 0 and miner.getMemoryRSS() > 0
    miner.processBatch([[], [], []])
    assert miner.queryPatterns() == {} and miner.getPatterns() == _patterns(a=3, ab=2)
    with pytest.deprecated_call():
        miner.startMine()
    assert miner._last_tid == 4 and miner.getPatterns() == _patterns(a=3, ab=2)
