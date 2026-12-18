"""CFI-Stream (Jiang and Gruenwald, KDD 2006, doi:10.1145/1150402.1150473).

Direct updates of all nonempty closed sets, including infrequent ones.
An inverted index replaces the paper's lexicographic DIU tree links. Grouping
intersections implements the closure checks without enumerating the powerset
of each arriving or expiring transaction. See docs/frequentPattern/closed.
"""
from __future__ import annotations

from collections import deque
from fractions import Fraction
from itertools import islice
from time import perf_counter

from ..basic.abstract import _streamFrequentPatterns


def _fraction(value):
    if (isinstance(value, bool) or not isinstance(value, (int, float))
            or not 0 < value <= 1):
        raise ValueError("minSup must be a fraction in (0, 1]")
    return Fraction(str(value))


class CFIStream(_streamFrequentPatterns):
    """Maintain exact closed itemsets in the last windowSize transactions."""

    def __init__(self, iFile, minSup, windowSize, batchSize=1, sep="\t"):
        """Use iFile=None for live input. batchSize only groups input for mine()."""
        self._min_sup = _fraction(minSup)
        for name, value in (("windowSize", windowSize), ("batchSize", batchSize)):
            if isinstance(value, bool) or not isinstance(value, int) or value < 1:
                raise ValueError(f"{name} must be a positive integer")
        super().__init__(iFile, minSup, batchSize=batchSize, sep=sep)
        self.windowSize = windowSize
        self._window = deque()
        self._closed = {}  # frozenset -> absolute support
        self._index = {}   # item -> closed sets containing it

    def _overlapping(self, transaction):
        candidates = set()
        for item in transaction:
            candidates.update(self._index.get(item, ()))
        return candidates

    def _add(self, transaction):
        if not transaction:
            return
        candidates = self._overlapping(transaction)
        if transaction in self._closed:
            # Closed sets are intersection-closed. No new node is possible.
            for pattern in candidates:
                if pattern <= transaction:
                    self._closed[pattern] += 1
            return

        # A new closure is X itself or an intersection of X with an old
        # closure. The old closure of each intersection has the largest
        # support among its generators. Count the incoming row only once.
        previous = {transaction: 0}
        for pattern in candidates:
            common = pattern & transaction
            previous[common] = max(previous.get(common, 0), self._closed[pattern])
        for pattern, count in previous.items():
            if pattern not in self._closed:
                for item in pattern:
                    self._index.setdefault(item, set()).add(pattern)
            self._closed[pattern] = count + 1

    def _expire(self, transaction):
        # Only subsets of X lose support. A strict superset inside X loses
        # the same unit, so it cannot tie a previously closed subset Y.
        # An outside superset Z can tie only if Z & X == Y: a larger
        # intersection would be an intervening closed set losing one too.
        affected = []
        outside = {}
        for pattern in self._overlapping(transaction):
            if pattern <= transaction:
                affected.append(pattern)
            else:
                common = pattern & transaction
                outside[common] = max(outside.get(common, 0), self._closed[pattern])
        for pattern in affected:
            remaining = self._closed[pattern] - 1
            if remaining > outside.get(pattern, 0):
                self._closed[pattern] = remaining
            else:
                del self._closed[pattern]
                for item in pattern:
                    bucket = self._index[item]
                    bucket.remove(pattern)
                    if not bucket:
                        del self._index[item]

    def _update(self, rows):
        for row in rows:
            if len(self._window) == self.windowSize:
                oldest = self._window.popleft()
                if oldest == row:
                    self._window.append(row)
                    continue
                self._expire(oldest)
            self._add(row)
            self._window.append(row)

    @staticmethod
    def _clean(row):
        if isinstance(row, (str, bytes)):
            raise TypeError("a transaction must be a collection of items")
        return frozenset(item for item in map(str, row) if item.strip())

    def processBatch(self, transactions: list[list[str]]):
        """Slide once per transaction, including empty transactions."""
        if not isinstance(transactions, list):
            raise TypeError("transactions must be a list of transactions")
        if not transactions:
            raise ValueError("a batch must contain at least one transaction")
        started = perf_counter()
        self._update([self._clean(row) for row in transactions])
        self._capture_metrics(started)

    def queryPatterns(self, minSup=None):
        """Return a fresh mapping of sorted item tuples to current counts."""
        minimum = self._min_sup if minSup is None else _fraction(minSup)
        threshold = minimum * len(self._window)
        return {tuple(sorted(items)): count for items, count in self._closed.items()
                if count >= threshold}

    def mine(self):
        """Replay the input from scratch and save the final window's results."""
        started = perf_counter()
        self._window.clear()
        self._closed.clear()
        self._index.clear()
        self._patterns = {}
        rows = map(self._clean, self._iter_transactions())
        while batch := list(islice(rows, self.batchSize)):
            self._update(batch)
        self._patterns = self.queryPatterns()
        self._capture_metrics(started)
        return self
