# Moment

## Overview

Moment maintains closed frequent itemsets and their exact counts over the
latest `windowSize` **transactions**. It updates the answer after each
transaction, even when several arrive in one batch.

A frequent itemset is **closed** if no proper superset has the same support.
For example, if every transaction containing A also contains B, then A and AB
have the same count and Moment omits A. AB can still be closed even if ABC
is frequent, provided ABC and every other proper superset occur less often.

## When to use it / when not to

Use Moment to track recent patterns while avoiding repeated counts for
itemsets that always occur together. Choose [DSTree](../basic/DSTree.md)
for all frequent itemsets, batch ranges or a different threshold per query.
Choose [DSTreeMaximal](../maximal/DSTreeMaximal.md) when you want only
itemsets with no frequent proper superset over a window of batches.

## Parameters

`Moment(iFile, minSup, windowSize, batchSize, sep="\t")`

| Name | Type | Meaning | Constraints |
|---|---|---|---|
| `iFile` | path, URL string, DataFrame or `None` | Replay input or use `None` for a live stream. | DataFrames need a `Transactions` column. |
| `minSup` | float | Fraction of the full window required for frequency. | Strictly between 0 and 1. |
| `windowSize` | int | Number of recent transactions to retain. | At least 1. Booleans are rejected. |
| `batchSize` | int | Number of transactions per replay batch. | At least 1. Booleans are rejected. The final batch may be smaller. |
| `sep` | str | Item separator for input and output. | Defaults to a tab. |

Pass a non-empty list of transactions to `processBatch()`. Duplicate items
count once per transaction. An empty transaction occupies a window slot.
Blank lines in a file or URL are skipped.

## Algorithm-specific methods

| Method | Meaning |
|---|---|
| `queryPatterns()` | Return the current closed frequent itemsets as sorted tuples of item strings mapped to exact counts. Accepts no frame or threshold arguments. |
| `getWindowLength()` | Return the current number of transactions, up to `windowSize`. |
| `getMinSupCount()` | Return the fixed minimum support count. |

`mine()` resets the window, replays the input and stores the final query.
`getPatterns()`, `getPatternsAsDataFrame()` and `save()` use that stored result.
Use `queryPatterns()` for live updates.

## Example

Figure 1 of the paper gives six transactions. With a four-transaction
window and a minimum count of two, the first full window covers transactions
1–4. Each subsequent arrival replaces the oldest transaction.

```python
from streamPAMI.frequentPattern.closed.Moment import Moment

miner = Moment(None, minSup=0.5, windowSize=4, batchSize=1)
for tid, items in enumerate(("CD", "AB", "ABC", "ABC", "ACD", "BC"), 1):
    miner.processBatch([list(items)])
    if tid >= 4:
        print(f"After transaction {tid}:", dict(sorted(miner.queryPatterns().items())))
```

```text
After transaction 4: {('A', 'B'): 3, ('A', 'B', 'C'): 2, ('C',): 3}
After transaction 5: {('A',): 4, ('A', 'B'): 3, ('A', 'B', 'C'): 2, ('A', 'C'): 3}
After transaction 6: {('A', 'B', 'C'): 2, ('A', 'C'): 3, ('B', 'C'): 3, ('C',): 4}
```

In the first window, A occurs three times and always with B. The arrival of
ACD makes A closed because it occurs four times while AB still occurs three
times.

## Accuracy guarantees and limitations

Moment uses `ceil(Fraction(str(minSup)) * windowSize)` as its inclusive
minimum count. This count stays fixed while the window fills. Each arrival
enters the window before the oldest transaction expires.

Moment maintains a closed enumeration tree and indexes closed nodes by
support and the sum of transaction IDs. streamPAMI retains a deque of
transactions and per-item ID sets in place of the paper's window FP-tree
and ID table. Memory usage depends on the retained transactions, the ID
sets and the size of the enumeration tree.

Section 4.1 gives an informal argument for exactness. streamPAMI checks
the output, node types, counts, ID sums and closed-node index against
brute force after every batch in its randomised tests.

## Reference

Y. Chi, H. Wang, P. S. Yu and R. R. Muntz, "Catch the moment: maintaining
closed frequent itemsets over a data stream sliding window", Knowledge and
Information Systems 10(3), 265-294, 2006,
[doi:10.1007/s10115-006-0003-0](https://doi.org/10.1007/s10115-006-0003-0).

## Tutorial

Run the example above offline. Move the print statement outside the
`if` block and remove the condition to see the window fill. See
[getting started](../../gettingStarted.md) for file and DataFrame input.
