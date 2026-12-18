# CFIStream

A frequent itemset is **closed** when no strict superset occurs equally often.
If every transaction containing A also contains B, reporting AB with its
count makes a separate entry for A redundant. Closed sets can still have
frequent supersets with lower support.

## Live example

```python
from streamPAMI.frequentPattern.closed.CFIStream import CFIStream

miner = CFIStream(None, minSup=0.5, windowSize=4)
miner.processBatch([["C", "D"], ["A", "B"], ["A", "B", "C"], ["A", "B", "C"]])
print(sorted(miner.queryPatterns().items()))
print(miner.queryPatterns(minSup=0.25)[("C", "D")])
miner.processBatch([["A", "B"]])
print(sorted(miner.queryPatterns().items()))
```

```text
[(('A', 'B'), 3), (('A', 'B', 'C'), 2), (('C',), 3)]
1
[(('A', 'B'), 4), (('A', 'B', 'C'), 2)]
```

After CD expires, every remaining occurrence of C is part of ABC.
The query therefore drops C even though its count still meets the threshold.

## Input and queries

- `windowSize` counts transactions. A batch can cross multiple window boundaries.
  During startup the denominator is the actual number of rows seen.
- `minSup` is a fraction in (0, 1]. A query override applies once.
  Results contain nonempty sorted tuples and exact absolute counts.
- Duplicate items in a row count once. Empty live rows advance the window.
  The shared file reader skips blank lines.
- For file, URL or DataFrame input, call `mine()` and then `getPatterns()`
  or `save()`. The final partial batch is included. For live updates use
  `queryPatterns()`. Only the current window is available.

## Algorithm and costs

[Jiang and Gruenwald, KDD 2006](https://doi.org/10.1145/1150402.1150473)
maintain all closed sets independently of the frequency threshold.
This implementation uses an inverted item-to-closure index in place of
explicit DIU tree edges. It also stores the active transactions for expiration.

On insertion, intersect the incoming row with existing overlapping closures.
Each distinct intersection inherits the maximum support of its generators
plus one. On expiration, decrement closed subsets of the outgoing row.
Remove a subset if its count reaches zero or ties an unaffected strict superset.
No window rescan is required.

Update work depends on the postings visited and the cost of intersecting
overlapping sets. Queries scan the closed sets and sort items in each result.
Memory includes the window, closed sets and index memberships. The number
of closures can grow exponentially with the number of distinct items, even
at a high query threshold.
