"""MineSW, Cheng, Ke and Ng, PAKDD 2006, doi:10.1007/11731139_53.

Maintaining Frequent Itemsets over High-Speed Data Streams, Algorithm 1.
Counts are lower bounds on support in the current sliding batch window.
Every reported itemset is frequent, but pruning can cause false negatives.

The prefix tree stores sparse per-batch contributions to expire counts
without retaining and re-mining the raw stream. A level-wise vertical
batch miner visits subsets before supersets. See the documentation for
the age rule, startup semantics and implementation choices.
"""
from __future__ import annotations

from collections import defaultdict, deque
from fractions import Fraction
from itertools import islice
from math import ceil
from time import perf_counter

from .abstract import _streamFrequentPatterns


class _Node:
    __slots__ = ("uid", "support", "counts", "children")

    def __init__(self, uid):
        self.uid = uid
        self.support = 0
        self.counts = deque()
        self.children = {}


class MineSW(_streamFrequentPatterns):
    """Approximate frequent itemsets over the most recent windowSize batches."""

    def __init__(self, iFile, minSup, windowSize, batchSize, r=0.1, sep="\t"):
        """Set relative support, window length, file batch size and relaxation rate."""
        if (isinstance(minSup, bool) or not isinstance(minSup, (int, float))
                or not 0 < minSup <= 1):
            raise ValueError("minSup must be a fraction in (0, 1]")
        if (isinstance(r, bool) or not isinstance(r, (int, float)) or not 0 <= r <= 1):
            raise ValueError("r must be a fraction in [0, 1]")
        for name, value in (("windowSize", windowSize), ("batchSize", batchSize)):
            if isinstance(value, bool) or not isinstance(value, int) or value < 1:
                raise ValueError(f"{name} must be a positive integer")
        super().__init__(iFile, minSup, batchSize=batchSize, sep=sep)
        self.windowSize = windowSize
        self.r = r
        self._sigma = Fraction(str(minSup))
        self._rate = Fraction(str(r))
        self._reset()

    def _reset(self):
        self._root = _Node(-1)
        self._sizes = deque(maxlen=self.windowSize)
        self._time = 0
        self._patterns = {}

    def _thresholds(self):
        # Definition 2. Index k uses the transaction mass of the last k
        # units and the configured width, even during initialization.
        result = [0]
        mass = 0
        for k, size in enumerate(reversed(self._sizes), 1):
            mass += size
            rate = self._rate + (1 - self._rate) * (k - 1) / self.windowSize
            result.append(ceil(self._sigma * mass * rate))
        return result

    def _expire(self, expired):
        stack = [self._root]
        while stack:
            parent = stack.pop()
            for item, node in list(parent.children.items()):
                if node.counts[0][0] == expired:
                    node.support -= node.counts.popleft()[1]
                    if not node.support:
                        del parent.children[item]
                        continue
                    # Algorithm 1 advances uid by one, even across a gap.
                    node.uid = expired + 1
                stack.append(node)

    def _update(self, rows):
        tids = defaultdict(set)
        for tid, row in enumerate(rows):
            if isinstance(row, (str, bytes)):
                raise TypeError("a transaction must be a collection of items")
            for item in map(str, row):
                if item.strip():
                    tids[item].add(tid)

        if len(self._sizes) == self.windowSize:
            self._expire(self._time - self.windowSize)
        self._sizes.append(len(rows))
        limits = self._thresholds()
        cutoff = max(1, limits[1])

        # Visit each level in lexical order. Existing nodes must be checked
        # even when this batch contributes zero. Only surviving, locally
        # frequent siblings generate extensions for the next level.
        level = {(): (self._root, tids)}
        while level:
            following = {}
            for prefix, (parent, candidates) in level.items():
                accepted = {}
                for item in sorted(parent.children.keys() | candidates.keys()):
                    pattern = prefix + (item,)
                    # Every immediate subset must have survived the previous
                    # level, including subsets on other branches of the trie.
                    subsets = [pattern[:j] + pattern[j+1:] for j in range(len(prefix))]
                    if any(sub not in level for sub in subsets):
                        parent.children.pop(item, None)
                        continue
                    ids = candidates.get(item, ())
                    node = parent.children.get(item)
                    if len(ids) >= cutoff:
                        if node is None:
                            node = parent.children[item] = _Node(self._time)
                        node.counts.append((self._time, len(ids)))
                        node.support += len(ids)
                    if node is None:
                        continue
                    age = min(self.windowSize, self._time - node.uid + 1)
                    if node.support < limits[age]:
                        del parent.children[item]
                        continue
                    extensions = {}
                    following[pattern] = (node, extensions)
                    if len(ids) >= cutoff:
                        for earlier, (other, targets) in accepted.items():
                            shared = other & ids
                            if len(shared) >= cutoff:
                                targets[item] = shared
                        accepted[item] = (ids, extensions)
            level = following
        self._time += 1

    def processBatch(self, transactions: list[list[str]]):
        """Advance one time unit. Empty rows count toward the denominator."""
        if not isinstance(transactions, list):
            raise TypeError("transactions must be a list of transactions")
        if not transactions:
            raise ValueError("a batch must contain at least one transaction")
        started = perf_counter()
        self._update(transactions)
        self._capture_metrics(started)

    def queryPatterns(self):
        """Return lower-bound counts meeting the current window's full threshold."""
        minimum = ceil(self._sigma * sum(self._sizes))
        result = {}
        stack = [((), self._root)]
        while stack:
            prefix, parent = stack.pop()
            for item, node in parent.children.items():
                if node.support >= minimum:
                    pattern = prefix + (item,)
                    result[pattern] = node.support
                    stack.append((pattern, node))
        return result

    def mine(self):
        """Reset and replay input, counting a partial final batch as one unit."""
        started = perf_counter()
        self._reset()
        source = self._iter_transactions()
        while batch := list(islice(source, self.batchSize)):
            self._update(batch)
        self._patterns = self.queryPatterns()
        self._capture_metrics(started)
        return self
