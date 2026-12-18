# MineSW

MineSW reports frequent itemsets over a sliding window of batches. Every
reported pattern meets the requested support in the actual window. A reported
count can be low, and a genuinely frequent pattern can be missing. Choose
[DSTree](DSTree.md) if you need exact counts or historical subranges.

## Live stream

```python
from streamPAMI.frequentPattern.basic.MineSW import MineSW

miner = MineSW(None, minSup=0.5, windowSize=2, batchSize=10, r=0.5)
for count in [2, 8, 10]:
    miner.processBatch([["tea"]] * count + [[]] * (10 - count))
    print(miner.queryPatterns())
```

```text
{}
{}
{('tea',): 18}
```

Each batch has ten rows. The relaxed cutoff is three, so the first two
occurrences are discarded. After batch two, tea occurs in ten of twenty
rows but only eight occurrences were retained. After batch three, batch one
has expired and the two remaining batches contribute 8 + 10.

## Replay a DataFrame

```python
import pandas as pd
from streamPAMI.frequentPattern.basic.MineSW import MineSW

data = pd.DataFrame({"Transactions": [["a", "b"], ["a"], ["b"], ["a", "b"]]})
miner = MineSW(data, minSup=0.5, windowSize=2, batchSize=2).mine()
print(sorted(miner.getPatterns().items()))
```

```text
[(('a',), 3), (('a', 'b'), 2), (('b',), 3)]
```

## Parameters and units

| Argument | Meaning |
|---|---|
| `iFile` | File path, URL, DataFrame with a Transactions column, or None for live input |
| `minSup` | Relative support σ in (0, 1] |
| `windowSize` | Positive integer w, the number of batches retained |
| `batchSize` | Positive integer, rows per batch during replay |
| `r` | Relaxation rate in [0, 1], default 0.1 |
| `sep` | Item separator for text, default tab |

Each call to `processBatch` advances one time unit. Batch lengths may vary.
The last partial replay batch advances the window too. Empty transactions
count toward its size. Duplicate items count once per transaction.
Queries during startup use all available batches. Only the current window
is supported. To change σ or r, construct a new miner and replay the input.

## How the threshold changes

The method follows Cheng, Ke and Ng,
[Maintaining Frequent Itemsets over High-Speed Data Streams](https://doi.org/10.1007/11731139_53),
PAKDD 2006, Definitions 1–2 and Algorithm 1.

1. Keep positive batch counts meeting `ceil(r × σ × batch_rows)`.
2. For a node of age k, let N(k) be the number of transactions in the
   latest k batches. Keep it if its cumulative count reaches
   `ceil(σ × N(k) × (r + (1 − r) × (k − 1) / w))`. Age is capped at w.
3. Report only retained counts reaching `ceil(σ × current_window_rows)`.
   Pruning and expiration never add unobserved support. This gives the
   no-false-positive guarantee. There is no fixed recall guarantee.

At r = 0 every observed batch pattern qualifies locally, but progressive
pruning can still remove patterns later. At r = 1 the local threshold equals
the full support fraction. Low thresholds on wide rows can generate
exponentially many candidates.

## Implementation notes

The lexical prefix tree retains sparse pairs of batch IDs and contributions.
Expiration subtracts a saved count instead of mining an outgoing batch again.
The node advances its insertion ID to the next unit after subtraction,
including across gaps, as in Algorithm 1. A pruned node loses its history.
The level-wise batch miner intersects transaction ID sets and checks all
immediate subsets before admitting a pattern. Temporary ID sets are discarded
after each update. The cost depends on eligible sibling pairs, their
intersections and the retained tree size. A node holds at most w counts.

[Open the worked notebook](https://github.com/Ojash-Shrestha/streamPAMI/blob/main/notebooks/frequentPattern/basic/MineSW.ipynb)
to compare the results with exact sliding-window counts.
