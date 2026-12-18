"""Moment maintains closed frequent itemsets over a sliding transaction window.

Y. Chi, H. Wang, P. S. Yu and R. R. Muntz, "Catch the moment: maintaining
closed frequent itemsets over a data stream sliding window", Knowledge and
Information Systems 10(3), 265-294, 2006, doi:10.1007/s10115-006-0003-0.

Correspondence with the paper (Chi et al., KAIS 2006, Sec. 2-4)
--------------------------------------------------------------
* MATCH (Sec. 2): add each transaction, then expire the oldest if necessary.
  Return exact counts of frequent non-empty itemsets with no proper superset
  of equal support. An empty transaction still takes one window slot.
* Threshold choice (footnote 3, Sec. 4.2): streamPAMI converts the fraction
  once to ceil(Fraction(str(minSup)) * windowSize). This inclusive count
  stays fixed during warm-up and during the temporary extra transaction.
* MATCH (Sec. 3.1-3.2): infrequent gateways bound infrequent supersets.
  Unpromising gateways have an earlier closed superset of equal support and
  have no closed descendants. Intermediate nodes have an equal-support child
  and lead to closed descendants. Closed nodes are indexed by support and
  the sum of their transaction IDs.
* MATCH (Figs. 4, 6, 9): Explore grows promising branches. Addition and
  Deletion visit relevant prefixes in lexicographic order and maintain joins
  with right siblings as they cross the threshold. As described in Sec. 3.4.2,
  an unpromising leaf can become infrequent on deletion. Fig. 9 lines 15-16
  apply recursively. If removing C also removes a previously frequent AC,
  its left sibling AB must lose ABC too (Sec. 3.1).
* New items: create zero-count singleton gateways before Addition. Remove
  zero-count singletons after Deletion.
* New children: count joins exactly in the updated window, including the
  arriving transaction only once. Explore newly frequent promising joins.
* Hash cleanup: re-key closed nodes when their counts change. Remove nodes
  leaving the closed class and every closed descendant of a pruned branch.
* DEVIATION (Sec. 3.3.2): a deque of (tid, frozenset) pairs and per-item tid
  sets replace the window FP-tree and tid table. Intersections give exact
  support and tid sums. Memory includes both window representations and the
  closed enumeration tree (CET).

Section 4.1 argues exactness informally. streamPAMI checks the result and
the maintained CET against brute force in tests/test_Moment.py.
"""
from collections import deque
from fractions import Fraction
from math import ceil
from time import perf_counter

from ..basic.abstract import _streamFrequentPatterns


class _Node:
    __slots__ = ("items", "kind", "support", "tid_sum", "children")

    def __init__(self, items, support=0, tid_sum=0):
        self.items = items
        self.kind = "INFREQUENT" if items else None
        self.support = support
        self.tid_sum = tid_sum
        self.children = {}

    @property
    def key(self):
        return self.support, self.tid_sum


class Moment(_streamFrequentPatterns):
    """Maintain closed frequent itemsets over the latest windowSize transactions."""

    def __init__(self, iFile, minSup, windowSize, batchSize, sep="\t"):
        if not isinstance(minSup, float) or not 0 < minSup < 1:
            raise ValueError("minSup must be a float in (0, 1)")
        for name, value in (("windowSize", windowSize), ("batchSize", batchSize)):
            if not isinstance(value, int) or isinstance(value, bool) or value < 1:
                raise ValueError(f"{name} must be an integer >= 1")
        super().__init__(iFile, minSup, batchSize=batchSize, sep=sep)
        self.windowSize = windowSize
        self._threshold = ceil(Fraction(str(minSup)) * windowSize)
        self._reset()

    def _reset(self):
        self._window = deque()
        self._tids = {}
        self._last_tid = 0
        self._root = _Node(())
        self._closed = {}
        self._patterns = {}

    def _frequent(self, node):
        return node.support >= self._threshold

    def _leftcheck(self, node):
        # Equal sums can collide, so also check order and actual containment.
        return any(other.items < node.items and set(node.items) < set(other.items)
                   for other in self._closed.get(node.key, ()))

    def _unindex(self, node):
        bucket = self._closed[node.key]
        bucket.remove(node)
        if not bucket:
            del self._closed[node.key]

    def _update_count(self, node, tid, change):
        if node.kind == "CLOSED":
            self._unindex(node)
        node.support += change
        node.tid_sum += change * tid
        if node.kind == "CLOSED":
            self._closed.setdefault(node.key, []).append(node)

    def _mark(self, node, kind):
        if node.kind == kind:
            return
        if node.kind == "CLOSED":
            self._unindex(node)
        node.kind = kind
        if kind == "CLOSED":
            self._closed.setdefault(node.key, []).append(node)

    def _classify(self, node):
        equal = any(child.support == node.support for child in node.children.values())
        self._mark(node, "INTERMEDIATE" if equal else "CLOSED")

    def _join(self, node, siblings):
        """Create children for frequent right siblings in the current window."""
        created = set()
        for sibling in siblings:
            if sibling.items <= node.items or not self._frequent(sibling):
                continue
            item = sibling.items[-1]
            items = node.items + (item,)
            tids = set.intersection(*(self._tids[i] for i in items))
            node.children[item] = _Node(items, len(tids), sum(tids))
            created.add(item)
        if created:
            node.children = dict(sorted(node.children.items()))
        return created

    def _explore(self, node, siblings):
        """Fig. 4: expand a gateway that has become frequent and promising."""
        if not self._frequent(node):
            self._mark(node, "INFREQUENT")
        elif self._leftcheck(node):
            self._mark(node, "UNPROMISING")
        else:
            self._join(node, siblings)
            for child in node.children.values():
                self._explore(child, node.children.values())
            self._classify(node)

    def _addition(self, node, transaction, tid, created=()):
        """Fig. 6: update siblings together before checking their descendants."""
        if not transaction.issuperset(node.items):
            return
        newly_frequent = []
        for item, child in node.children.items():
            if item in transaction and item not in created:
                self._update_count(child, tid, 1)
            if child.kind == "INFREQUENT" and self._frequent(child):
                newly_frequent.append(child)

        for child in node.children.values():
            if not self._frequent(child):
                self._mark(child, "INFREQUENT")
            elif self._leftcheck(child):
                self._mark(child, "UNPROMISING")
            elif child.kind in ("INFREQUENT", "UNPROMISING"):
                self._explore(child, node.children.values())
            else:
                joins = self._join(child, newly_frequent)
                self._addition(child, transaction, tid, joins)
                if child.kind != "CLOSED":
                    self._classify(child)

    def _prune(self, node):
        for child in node.children.values():
            if child.kind == "CLOSED":
                self._unindex(child)
            self._prune(child)
        node.children.clear()

    def _deletion(self, node, transaction, tid, removed=()):
        """Fig. 9: remove obsolete joins and prune branches at new gateways."""
        if not transaction.issuperset(node.items):
            return
        newly_infrequent = list(removed)
        for item, child in node.children.items():
            if item in transaction:
                was_frequent = self._frequent(child)
                self._update_count(child, tid, -1)
                if was_frequent and not self._frequent(child):
                    newly_infrequent.append(child)

        for child in node.children.values():
            if not self._frequent(child):
                self._prune(child)
                self._mark(child, "INFREQUENT")
            elif child.kind == "UNPROMISING":
                continue
            elif self._leftcheck(child):
                self._prune(child)
                self._mark(child, "UNPROMISING")
            else:
                removed_joins = []
                for sibling in newly_infrequent:
                    if child.items < sibling.items:
                        join = child.children.pop(sibling.items[-1])
                        # A previously frequent join can itself have supplied
                        # right-sibling extensions at the next level.
                        if self._frequent(join):
                            removed_joins.append(join)
                        if join.kind == "CLOSED":
                            self._unindex(join)
                        self._prune(join)
                self._deletion(child, transaction, tid, removed_joins)
                if child.kind == "CLOSED":
                    self._classify(child)

    def _add_transaction(self, transaction):
        self._last_tid += 1
        tid = self._last_tid
        self._window.append((tid, transaction))
        new_items = transaction.difference(self._tids)
        for item in new_items:
            self._tids[item] = set()
            self._root.children[item] = _Node((item,))
        if new_items:
            self._root.children = dict(sorted(self._root.children.items()))
        for item in transaction:
            self._tids[item].add(tid)
        self._update_count(self._root, tid, 1)
        self._addition(self._root, transaction, tid)

    def _delete_oldest(self):
        tid, transaction = self._window.popleft()
        self._update_count(self._root, tid, -1)
        self._deletion(self._root, transaction, tid)
        for item in transaction:
            self._tids[item].remove(tid)
            if not self._tids[item]:
                del self._tids[item]
                del self._root.children[item]

    def processBatch(self, transactions: list[list[str]]):
        """Process transactions in arrival order, sliding after each addition."""
        if not isinstance(transactions, list):
            raise TypeError("transactions must be a list of transactions")
        if not transactions:
            raise ValueError("a batch must contain at least one transaction")
        started = perf_counter()
        for transaction in transactions:
            self._add_transaction(frozenset(map(str, transaction)))
            if len(self._window) > self.windowSize:
                self._delete_oldest()
        self._capture_metrics(started)

    def queryPatterns(self):
        """Return the closed frequent itemsets and their exact current supports."""
        return {node.items: node.support for bucket in self._closed.values() for node in bucket}

    def getWindowLength(self):
        """Return the number of transactions currently retained."""
        return len(self._window)

    def getMinSupCount(self):
        """Return the fixed minimum count, including during warm-up."""
        return self._threshold

    def mine(self):
        """Replay the input and store the closed patterns of the final window."""
        started = perf_counter()
        self._reset()
        batch = []
        for transaction in self._iter_transactions():
            batch.append(transaction)
            if len(batch) == self.batchSize:
                self.processBatch(batch)
                batch = []
        if batch:
            self.processBatch(batch)
        self._patterns = self.queryPatterns()
        self._capture_metrics(started)
        return self
