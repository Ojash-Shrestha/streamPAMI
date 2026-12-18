# Stream playground

[Open the interactive demo](https://ojash-shrestha.github.io/streamPAMI/)

Start at batch 6 of **Morning to evening** with 35% minimum support and a three-batch window. DSTree finds rice in 13 of the last 30 baskets. All 13 also contain tea, so Moment reports the closed pair and omits rice alone. Select **Show %** to compare the share of baskets each miner reports. FPStream and LossyCounting use all processed baskets here, even when the sliding window changes.

The page replays seven Python miners on three deterministic synthetic streams. Each has ten batches of ten baskets. The table shows the union of reported patterns. A dash means the miner omitted that itemset. Playback speed has no relation to execution time.

## Reproduce locally

With the project dependencies installed, run these commands from the repository root.

```sh
PYTHONPATH=. python playground/build.py
PYTHONPATH=. python playground/check.py
python -m http.server 8000 --directory playground/site
```

Open [localhost:8000](http://localhost:8000/). The static site also works by opening `site/index.html` directly.

The generator calls each miner's `processBatch` and `queryPatterns` for every batch. The check regenerates the replay, compares it to the committed file, and independently enumerates basket subsets. It checks exact, closed and maximal results and verifies that reported approximate counts are positive and do not exceed observed counts on these samples.

## Publish updates

GitHub Pages serves the root of the `gh-pages` branch. After rebuilding and checking, commit the source and generated replay to `main`. Copy the contents of `playground/site/`, including `.nojekyll`, to the root of a separate `gh-pages` checkout, review the diff, commit and push that branch. Publishing is separate from changes to `main`.
