<h1 align="center"><img src="images/readme/banner.png" alt="streamPAMI — Pattern mining for data streams" width="100%"></h1>

<p align="center">
  <a href="https://github.com/Ojash-Shrestha/streamPAMI/actions/workflows/tests.yml"><img alt="Tests" src="https://github.com/Ojash-Shrestha/streamPAMI/actions/workflows/tests.yml/badge.svg"></a>
  <a href="pyproject.toml"><img alt="Python 3.9 or newer" src="https://img.shields.io/badge/Python-3.9%2B-66E8CD?style=flat-square&amp;labelColor=101D34"></a>
  <a href="#algorithms"><img alt="9 miners" src="https://img.shields.io/badge/Miners-9-52D9FF?style=flat-square&amp;labelColor=101D34"></a>
  <a href="LICENSE"><img alt="GNU GPL v3" src="https://img.shields.io/badge/License-GPLv3-BFAAFF?style=flat-square&amp;labelColor=101D34"></a>
  <a href="CHANGELOG.md"><img alt="Alpha" src="https://img.shields.io/badge/Status-Alpha-FFCC85?style=flat-square&amp;labelColor=101D34"></a>
</p>

<p align="center">
  <a href="https://ojash-shrestha.github.io/streamPAMI/"><strong>Interactive playground</strong></a> ·
  <a href="#quick-start"><strong>Quick start</strong></a> ·
  <a href="#algorithms"><strong>Algorithms</strong></a> ·
  <a href="docs/README.md"><strong>Docs</strong></a> ·
  <a href="#documentation-and-tutorials"><strong>Notebooks</strong></a> ·
  <a href="#evaluation"><strong>Benchmarks</strong></a> ·
  <a href="#references"><strong>Papers</strong></a>
</p>

**streamPAMI** finds patterns in transaction streams as new data arrives.
Replay a dataset or feed live batches through the same Python interface.
The library follows the conventions of [PAMI](https://github.com/UdayLab/PAMI)
and is developed at [UdayLab](https://github.com/UdayLab), University of Aizu.

[Try the playground](https://ojash-shrestha.github.io/streamPAMI/) to step through batches and compare runtime, peak Python memory and pattern support across three to six miners without installing Python. [Reproduce the results](playground/README.md).

## Quick start

Install this fork with Python 3.9 or newer.

```shell
python -m pip install git+https://github.com/Ojash-Shrestha/streamPAMI.git
```

Run MineSW on two small batches without downloading a dataset. Each value
is the retained count of the corresponding itemset.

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

<details>
<summary><strong>Watch the window slide across three live batches</strong></summary>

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

For tilted-time history, see the [FPStream examples](docs/frequentPattern/basic/FPStream.md).

</details>

## Algorithms

![Nine miners by pattern family. Four frequent, two closed, two maximal, one high utility.](images/readme/families.svg)

Start with **DSTree** for exact counts over recent batches. Choose **MineSW**
if some omissions are acceptable. For closed patterns, **Moment** fixes the
support cutoff at startup and **CFIStream** lets you change it with each query.

[Compare window models and accuracy guarantees →](docs/choosingAnAlgorithm.md)

| Miner | Pattern type | Window | Result |
|---|---|---|---|
| [FPStream](docs/frequentPattern/basic/FPStream.md) | Frequent | Tilted-time frames | Approximate counts under the [stated conditions](#accuracy-guarantees) |
| [DSTree](docs/frequentPattern/basic/DSTree.md) | Frequent | Sliding batches | Exact counts, including selected batch ranges |
| [MineSW](docs/frequentPattern/basic/MineSW.md) | Frequent | Sliding batches | Lower-bound counts, possible omissions |
| [LossyCounting](docs/frequentPattern/basic/LossyCounting.md) | Frequent | Processed landmark stream | Bounded undercounts, possible extra candidates |
| [Moment](docs/frequentPattern/closed/Moment.md) | Closed | Sliding transactions | Exact counts with a fixed support cutoff |
| [CFIStream](docs/frequentPattern/closed/CFIStream.md) | Closed | Sliding transactions | Exact counts |
| [DSTreeMaximal](docs/frequentPattern/maximal/DSTreeMaximal.md) | Maximal | Sliding batches | Exact counts from DSTree and a maximality filter |
| [INSTANT](docs/frequentPattern/maximal/INSTANT.md) | Maximal | Landmark stream | Fixed integer threshold, unknown supports stored as None |
| [HUPMS](docs/highUtilityPattern/basic/HUPMS.md) | High utility | Sliding batches | Exact utility with positive item utilities |

DSTreeMaximal is a streamPAMI composition. The DSTree paper describes its
underlying miner. See the [INSTANT notes](docs/frequentPattern/maximal/INSTANT.md)
for the completeness caveat and corrections to the published figures.

## Documentation and tutorials

Start with the [documentation index](docs/README.md) for installation, the
common API and [help choosing an algorithm](docs/choosingAnAlgorithm.md). The notebooks include executed
examples for replaying a dataset and feeding live batches.

| Algorithm | Docs page | Notebook | Colab |
|---|---|---|---|
| FPStream | [Documentation](docs/frequentPattern/basic/FPStream.md) | [Tutorial](notebooks/frequentPattern/basic/FPStream.ipynb) | [![Open In Colab](https://colab.research.google.com/assets/colab-badge.svg)](https://colab.research.google.com/github/Ojash-Shrestha/streamPAMI/blob/main/notebooks/frequentPattern/basic/FPStream.ipynb) |
| DSTree | [Documentation](docs/frequentPattern/basic/DSTree.md) | [Tutorial](notebooks/frequentPattern/basic/DSTree.ipynb) | [![Open In Colab](https://colab.research.google.com/assets/colab-badge.svg)](https://colab.research.google.com/github/Ojash-Shrestha/streamPAMI/blob/main/notebooks/frequentPattern/basic/DSTree.ipynb) |
| MineSW | [Documentation](docs/frequentPattern/basic/MineSW.md) | [Tutorial](notebooks/frequentPattern/basic/MineSW.ipynb) | [![Open In Colab](https://colab.research.google.com/assets/colab-badge.svg)](https://colab.research.google.com/github/Ojash-Shrestha/streamPAMI/blob/main/notebooks/frequentPattern/basic/MineSW.ipynb) |
| LossyCounting | [Documentation](docs/frequentPattern/basic/LossyCounting.md) | [Tutorial](notebooks/frequentPattern/basic/LossyCounting.ipynb) | [![Open In Colab](https://colab.research.google.com/assets/colab-badge.svg)](https://colab.research.google.com/github/Ojash-Shrestha/streamPAMI/blob/main/notebooks/frequentPattern/basic/LossyCounting.ipynb) |

## Working with streams

| Task | Method |
|---|---|
| Replay a dataset | `mine()` |
| Add a live batch | `processBatch(transactions)` |
| Inspect the current window | `queryPatterns()` |
| Export a replay result | `getPatternsAsDataFrame()` or `save(path)` |
| Check runtime and memory | `getRuntime()`, `getMemoryRSS()`, `getMemoryUSS()` |

**Live queries** leave the result of the last `mine()` call unchanged. To export a live snapshot, use the dictionary returned by `queryPatterns()`. See [getting started](docs/gettingStarted.md) for accepted formats and examples.

<details>
<summary><strong>Input formats, parameters and output methods</strong></summary>

![Inputs and outputs of a streamPAMI algorithm](images/inputOutputStreamPAMI.png)

**Inputs** (example: FP-Stream)

| Parameter | Meaning |
|---|---|
| `iFile` | Input stream: a file path, a URL, or a pandas DataFrame with a `Transactions` column (same formats as PAMI). Use `None` when feeding batches yourself with `processBatch()`. |
| `minSup` | Minimum support σ as a **fraction** in (0, 1) of the transactions in the queried period. Unlike PAMI, absolute counts are not accepted, because the size of a period depends on the query. |
| `epsilon` | Maximum support error ε, in (0, minSup). Smaller is more accurate but uses more memory. |
| `batchSize` | Number of transactions per batch when reading `iFile`. |
| `sep` | Item separator (default: tab). |

**Outputs**

The table illustrates FPStream. For MineSW, use `queryPatterns()` with no
arguments. It returns the current batch window. See the [API guide](docs/gettingStarted.md)
for the query options of each miner.

| Method | Returns |
|---|---|
| `mine()` | Replays `iFile` and stores the final answer for the miner’s query horizon. |
| `getPatterns()` | `{(item, ...): support}` from the last `mine()`. |
| `getPatternsAsDataFrame()` | The same, as a DataFrame with columns `Patterns` and `Support`. |
| `save(oFile)` | Writes `pattern:support` lines. |
| `processBatch(transactions)` | Adds one batch to the summary. |
| `queryPatterns(startFrame, endFrame)` | Patterns for a period made of time frames (0 = newest). Can be called at any time. |
| `getTimeFrames()` | The batch range `(start, end)` covered by each time frame, newest first. |
| `getRuntime()`, `getMemoryRSS()`, `getMemoryUSS()`, `printResults()` | As in PAMI. |

</details>

## Accuracy guarantees

Approximate stream algorithms trade accuracy for memory. Every algorithm in streamPAMI states its
guarantee, and the test suite checks that guarantee against a brute-force miner.

**FP-Stream** (Giannella et al., 2003). The guarantee holds only when σ > 2·ε and
the queried period **starts at the newest time frame**. For such a period with W
transactions and true support f:

1. Every pattern with f ≥ σ·W is returned (no false negatives).
2. Each returned support lies in [f − ε·W, f].
3. Patterns with f between (σ − ε)·W and σ·W may also be returned.

**Known limitations.** With ε ≥ σ/2, false negatives are possible, and the constructor emits a
`UserWarning`. For periods that start at an older frame, a frequent pattern can be missed when
recent batches are much larger than older ones. A reproducible case is recorded in
`tests/test_FPStream.py::test_false_negative_older_period_uneven_batches`.

**DSTree** is exact over any contiguous range of batches in its sliding window of
`windowSize` batches. Empty transactions supplied to `processBatch` count towards the support
denominator; blank lines in files and URLs are skipped. Its tree retains the window's
transactions, compressed by shared prefixes, so memory grows with the window and its per-node
batch counts; it has no epsilon-bounded summary.

**[MineSW](docs/frequentPattern/basic/MineSW.md)** retains counts meeting a relaxed
batch threshold and raises the retention threshold with age. Each output count
is at least `ceil(minSup × window_rows)` and at most the true count. A frequent
itemset can be missed. The window contains the most recent `windowSize` batches,
including a partial final batch during replay.

**[Moment](docs/frequentPattern/closed/Moment.md)** returns exact counts for
closed frequent itemsets. The minimum count is fixed at
`ceil(minSup × windowSize)` from the first transaction. For example, at
`minSup=0.5` and `windowSize=4`, a pattern needs two occurrences even
when only one transaction has arrived.

**[CFIStream](docs/frequentPattern/closed/CFIStream.md)** returns exact closed
frequent itemsets over the last `windowSize` transactions. During startup it computes
the threshold from the number of transactions seen so far. You can change
`minSup` at query time without replaying the stream.

**Lossy Counting** (Manku and Motwani, 2002) uses a landmark window: queries cover
the whole processed stream of N transactions. Every itemset with true count
at least minSup * N is returned; no output has true count below
(minSup - epsilon) * N; each reported count is between the true count minus
epsilon * N and the true count. `batchSize` must be a multiple of
`ceil(1/epsilon)`. Trailing transactions that do not fill a bucket are held
unprocessed, excluded from N and the guarantees, and reported with a warning and
`getHeldCount()`. The paper's Buffer/Trie/SetGen data structures and SetGen pruning
are not reproduced; every tracked itemset is counted exactly each batch.

## Evaluation

These historical measurements cover FP-Stream and DSTree only.

[Reproduce the experiments](benchmarks/README.md) · [View recorded results](benchmarks/results)

<details>
<summary><strong>Experiment setup, performance plots and precision–recall results</strong></summary>

The stream is queried after every batch of 10,000 transactions. FP-Stream queries
the whole stream so far, with epsilon = 0.1 * minSup; DSTree queries its sliding
window of three batches. Each is compared with exact FP-growth from PAMI,
re-mined after every batch over the same horizon with integer support threshold
ceil(minSup * W). We use minSup values 0.006, 0.007, 0.008, 0.009 and 0.010, with
five repetitions in fresh subprocesses per method and configuration. All 100 runs
are randomised together with fixed seed 20261020. The plots show final pattern
counts, median total runtime across all ten batches, and median process peak
memory. Runtime and memory error bars span the minimum to maximum of the five
repetitions. These measurements describe one laptop. We call a method faster or
slower only when its min–max runtime range does not overlap the other method's;
overlapping or touching ranges are described as similar.

Dataset: [T10I4D100K](https://u-aizu.ac.jp/~udayrage/datasets/transactionalDatabases/Transactional_T10I4D100K.csv).
The supplied file contains 99,935 transactions, so the final batch contains 9,935;
all thresholds use actual transaction counts. Dataset reading is excluded from
runtime. Baseline runtime includes preparing its temporary input file at each
batch. Memory includes imports, the preloaded dataset, tree state and retained
answers for validation, in decimal MB.

| Machine / software | Captured value |
|---|---|
| OS | Windows-10-10.0.26200-SP0 |
| CPU | Intel(R) Core(TM) i7-14650HX, 24 logical CPUs |
| RAM | 34.049 GB |
| Python | 3.11.9 |
| pandas | 3.0.6 |
| PAMI | 2026.10.13.1 |
| streamPAMI commit measured | `ea79897f34a2829051bcaf62faca44184a9dd91b` |
| Run-order seed | `20261020` |

### FP-Stream: whole stream

FP-Stream returned more patterns than the exact baseline at every setting, as
its query threshold also admits candidates below minSup. Runtimes were similar
to PAMI's at all five settings because the observed ranges overlapped. Its
peak-memory ranges were below PAMI's at every setting on this laptop.

![FP-Stream and exact FP-growth: final pattern counts](images/fpstream_patterns.png)

![FP-Stream and exact FP-growth: total runtime](images/fpstream_runtime.png)

![FP-Stream and exact FP-growth: peak memory](images/fpstream_memory.png)

### DSTree: last three batches

streamPAMI's DSTree is an eager-maintenance variant (see its docstring), so runtime and memory describe this implementation, not the original authors' design.

DSTree's pattern sets and supports matched PAMI after every batch in all
repetitions. Runtimes were similar at minSup 0.006. DSTree was slower at 0.007,
0.008, 0.009 and 0.010, where the runtime ranges did not overlap PAMI's. Its
peak-memory ranges were lower at 0.006–0.008, overlapped PAMI's at 0.009, and
were higher at 0.010. The CSVs retain every repetition.

![DSTree and exact FP-growth: final pattern counts](images/dstree_patterns.png)

![DSTree and exact FP-growth: total runtime](images/dstree_runtime.png)

![DSTree and exact FP-growth: peak memory](images/dstree_memory.png)

### FP-Stream precision and recall

Final recall was 1.0 at every minSup in every repetition. Precision ranged from
0.8257 to 0.9145; the additional patterns account for the difference from 1.0.

![FP-Stream: final precision and recall against exact FP-growth](images/fpstream_precision_recall.png)

Reproduce from the repository root with the project's `.venv` activated and the
`bench` extra installed:

```shell
python benchmarks/run_benchmarks.py --data benchmarks/data/Transactional_T10I4D100K.csv && python benchmarks/plot_benchmarks.py
```

See [benchmarks/README.md](benchmarks/README.md) for the pilot command, measurement
boundaries, machine details, raw CSV results and real console output.

</details>

## Development

For development, clone the repository and install the test dependencies.

```shell
git clone https://github.com/Ojash-Shrestha/streamPAMI.git
cd streamPAMI
python -m pip install -e ".[dev]"
```

See [getting started](docs/gettingStarted.md) for input formats and
[the changelog](CHANGELOG.md) for updates.

## Testing

```shell
python -m pytest -q
python -m pytest -q tests/test_MineSW.py
```

The [MineSW tests](tests/test_MineSW.py) reproduce the paper’s progressive
thresholds, compare each slide with an independent reference implementation,
and check every reported support against exact counting. The suite also
covers expiration, re-entry, changing distributions and incomplete batches.
Known FPStream limitations have strict expected-failure tests.

## Contributing

Contributions are welcome: bug reports, fixes, documentation and new algorithms. A new algorithm must:

1. follow the PAMI layout: `streamPAMI/<patternFamily>/<variant>/<Algorithm>.py`;
2. state its paper reference and accuracy guarantee in its docstring;
3. come with a test against the brute-force oracle that checks that guarantee after every batch.

<details>
<summary><strong>Development and review workflow</strong></summary>

![streamPAMI development, review and release workflow](images/developmentWorkflowStreamPAMI.png)

For a new miner, check the original paper, document implementation choices,
and compare results against a brute-force oracle after each batch. Test
boundary conditions and mutations before requesting independent review.

</details>

## References

- J. Cheng, Y. Ke and W. Ng, [Maintaining Frequent Itemsets over High-Speed Data Streams](https://doi.org/10.1007/11731139_53), PAKDD 2006.
- Y. Chi, H. Wang, P. S. Yu and R. R. Muntz, [Catch the moment: maintaining closed frequent itemsets over a data stream sliding window](https://doi.org/10.1007/s10115-006-0003-0), Knowledge and Information Systems 10(3), 265–294, 2006.
- N. Jiang and L. Gruenwald, [CFI-Stream: Mining Closed Frequent Itemsets in Data Streams](https://doi.org/10.1145/1150402.1150473), KDD 2006.
- C. Giannella, J. Han, J. Pei, X. Yan and P. S. Yu, "Mining Frequent Patterns in Data Streams at
  Multiple Time Granularities", *Next Generation Data Mining*, 2003.
  [PDF](https://www2.cs.sfu.ca/~jpei/publications/fpstm03.pdf)
- C. K.-S. Leung and Q. I. Khan, "DSTree: A Tree Structure for the Mining of Frequent
  Sets from Data Streams", Proc. IEEE ICDM, 2006, pp. 928-932, doi:10.1109/ICDM.2006.62.
- G. S. Manku and R. Motwani, "Approximate Frequency Counts over Data Streams",
  Proc. 28th VLDB Conference, Hong Kong, 2002.
- G. Mao, X. Wu, X. Zhu, G. Chen and C. Liu, "Mining maximal frequent itemsets from
  data streams", Journal of Information Science 33(3), 251-262, 2007,
  doi:10.1177/0165551506068179.
- C. F. Ahmed, S. K. Tanbeer, B.-S. Jeong and H.-J. Choi, "Interactive mining of high
  utility patterns over data streams", Expert Systems with Applications 39(15),
  11979-11991, 2012, doi:10.1016/j.eswa.2012.03.062.

---

<p align="center">
  <strong>streamPAMI</strong> &nbsp;·&nbsp; <a href="https://u-aizu.ac.jp/en/">University of Aizu</a> &nbsp;·&nbsp; <a href="LICENSE">GPL v3</a> &nbsp;·&nbsp; <a href="https://github.com/Ojash-Shrestha/streamPAMI/issues">Report an issue</a> &nbsp;·&nbsp; <a href="#quick-start">Back to quick start ↑</a>
</p>
