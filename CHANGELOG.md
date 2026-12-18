# Changelog

## 2026.11.11.1 (unreleased)

- **Moment** maintains exact closed frequent itemsets in a sliding transaction
  window with a fixed minimum count. [Chi et al., 2006](https://doi.org/10.1007/s10115-006-0003-0)
- **MineSW** adds approximate frequent itemsets over a sliding batch window,
  using progressive support thresholds and conservative counts.
  [PAKDD 2006](https://doi.org/10.1007/11731139_53)
- **CFIStream** adds exact closed itemsets over a sliding transaction window
  with an inverted index for closure updates.
  [KDD 2006](https://doi.org/10.1145/1150402.1150473)
- **FPStream** implements the tilted-time frequent pattern miner described by
  C. Giannella, J. Han, J. Pei, X. Yan and P. S. Yu in “Mining Frequent Patterns
  in Data Streams at Multiple Time Granularities”, *Next Generation Data Mining*, 2003.
- **DSTree** implements sliding-window frequent itemset mining from C. K.-S. Leung
  and Q. I. Khan, “DSTree: A Tree Structure for the Mining of Frequent Sets from
  Data Streams”, Proc. IEEE ICDM, 2006, pp. 928–932. [DOI](https://doi.org/10.1109/ICDM.2006.62)
- **LossyCounting** implements landmark frequent itemset mining from G. S. Manku
  and R. Motwani, “Approximate Frequency Counts over Data Streams”, Proc. 28th
  VLDB Conference, Hong Kong, 2002.
- **DSTreeMaximal** is a streamPAMI composition that combines Leung and Khan’s
  DSTree (ICDM, 2006) with streamPAMI’s own maximality filter.
- **INSTANT** implements maximal frequent itemset mining from G. Mao, X. Wu,
  X. Zhu, G. Chen and C. Liu, “Mining maximal frequent itemsets from data streams”,
  *Journal of Information Science* 33(3), 251–262, 2007. [DOI](https://doi.org/10.1177/0165551506068179)
- **HUPMS** implements sliding-window high-utility pattern mining from C. F. Ahmed,
  S. K. Tanbeer, B.-S. Jeong and H.-J. Choi, “Interactive mining of high utility
  patterns over data streams”, *Expert Systems with Applications* 39(15),
  11979–11991, 2012. [DOI](https://doi.org/10.1016/j.eswa.2012.03.062)
- Documentation covers installation, algorithm selection, each miner’s API and
  the release process. Executed tutorial notebooks cover FPStream, DSTree and
  LossyCounting.
- GitHub Actions runs the fast suite on pushes and pull requests and the full
  suite on a schedule or on demand. The release workflow validates distributions
  and uses Trusted Publishing for PyPI and TestPyPI.
