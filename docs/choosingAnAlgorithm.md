# Choosing an algorithm

The three basic frequent-pattern miners below accept relative support thresholds and return counts. Their
query horizons and retained state differ. See [getting started](gettingStarted.md)
for the shared API. The constructor's minSup is the default; DSTree can override
it for each query without replaying the stream.

| Question | FPStream | DSTree | LossyCounting |
|---|---|---|---|
| Window | Tilted-time frames: older batches merge into coarser frames. | Sliding window of the last `windowSize` batches. | Landmark window: all processed transactions since the start. |
| Exact or approximate? | Approximate, subject to the conditions below. | Exact over any contiguous batch range in the window. | Approximate over the processed landmark stream. |
| What is stored? | Retained itemsets and pruned per-frame support tables. | Window transactions in a canonical prefix tree, with per-batch node counts. | Itemset counts and error bounds in a dictionary; temporary batch FP-tree and item occurrence sets. |
| Memory behaviour | Depends on retained itemsets and logarithmic frame history; tighter error can retain more. | Grows with window transactions, prefix sharing and per-node batch counts. | Depends on retained itemsets, batch size and the held suffix; this is not the paper's Trie/SetGen layout. |
| When does mining work happen? | FP-growth during batch updates; queries sum retained tables. | Updates maintain the tree; FP-growth runs only when queried. | FP-growth and exact tracked-itemset counting during updates; queries filter stored counts. |
| Can minSup change at query time? | No: counts below the construction-time epsilon threshold are discarded; construct a new miner and replay. | Yes: pass `minSup` to `queryPatterns`. | No: counts below the construction-time epsilon threshold are discarded; construct a new miner and replay. |
| Main weakness | Guaranteed recall requires `minSup > 2*epsilon` and a period starting at the newest frame; older periods have a known limitation. | Retains the current window's compressed transactions; repeated queries repeat mining work. | No historical subrange queries; batches must contain whole buckets and trailing input may be held. |

## Use FPStream when

- You want approximate history at several time granularities.
- Your guaranteed queries start at the newest frame and satisfy `minSup > 2*epsilon`.
- You accept that pruning can discard old detail. Do not use it for exact answers
  or assume the same guarantee for an older-only frame range.

See [FPStream](frequentPattern/basic/FPStream.md).

## Use DSTree when

- You need exact results over recent batches or any contiguous range within them.
- You can retain the window's transactions in compressed form.
- Mining on demand fits your query rate. Do not choose it expecting an
  epsilon-controlled summary or queries over batches that have left the window.

This is an eager-maintenance variant; its update costs and memory describe this
implementation, not necessarily the original paper's design. See [DSTree](frequentPattern/basic/DSTree.md).

## Use LossyCounting when

- You want approximate counts from the start of the processed stream.
- Your batch lengths can be positive multiples of `ceil(1/epsilon)`.
- You accept extra candidates below minSup and an unprocessed incomplete bucket.
  Do not use it for a sliding horizon or frame-range queries.

See [LossyCounting](frequentPattern/basic/LossyCounting.md).

## Closed frequent itemsets

Use [Moment](frequentPattern/closed/Moment.md) for exact counts over the
latest `windowSize` **transactions**. It omits a frequent itemset when a
larger itemset occurs in exactly the same transactions. It keeps both when
both are closed and their counts differ. The minimum count stays fixed as
the window fills. Choose DSTree for all frequent subsets or batch-range queries.

## Maximal frequent itemsets

[DSTreeMaximal](frequentPattern/maximal/DSTreeMaximal.md) is a **streamPAMI
composition, not a published algorithm**: DSTree's exact frequent itemsets are
followed by streamPAMI's own maximality filter. The maximal step is not
attributed to Leung and Khan, whose paper describes the underlying DSTree.

Use maximal itemsets for a compact summary with no frequent proper supersets.
Counts of non-maximal frequent subsets are not returned; use plain DSTree when
you need those counts. The composition retains DSTree's window and first mines
all frequent itemsets, so a smaller output does not imply less mining work or
memory. It inherits frame-range queries and query-time minSup.

[INSTANT](frequentPattern/maximal/INSTANT.md) is Mao et al.'s published
landmark-stream algorithm. Use it when you want maximal itemsets over the
whole history with a **fixed integer support count**. It updates the answer
as transactions arrive; `queryPatterns()` takes no arguments and returns
`None` for every support, because the exact counts are unknown. It retains
intermediate antichains, whose memory and processing costs grow with the
threshold and observed itemsets. See its page for the figure typo fixes and
the paper's theory caveats, including empirical rather than proved completeness.
Prefer DSTreeMaximal for a recent window, fractional thresholds, query-time
minSup changes or exact counts.

## High-utility patterns

Frequency measures how often an itemset occurs; utility measures the sum of its
items' positive utilities in containing transactions. Use [HUPMS](highUtilityPattern/basic/HUPMS.md)
for exact utility results over the last `windowSize` batches or a contiguous
range within them. Supply item-to-utility dictionaries or utility-format input,
and use `minUtil`, a fraction of the queried range's total transaction utility.

HUPMS supports a different minUtil per query without replay. It retains window
transactions as well as its HUS-tree, and mines candidates afresh on each query.
Choose it when those utility totals matter, rather than a frequency count;
negative utilities and batches outside the retained window are not supported.
