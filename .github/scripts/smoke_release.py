"""Exercise the public mining API of each algorithm from the installed wheel."""

import pandas as pd

from streamPAMI import __version__
from streamPAMI.frequentPattern.basic.DSTree import DSTree
from streamPAMI.frequentPattern.basic.FPStream import FPStream
from streamPAMI.frequentPattern.basic.LossyCounting import LossyCounting
from streamPAMI.frequentPattern.basic.MineSW import MineSW
from streamPAMI.frequentPattern.closed.CFIStream import CFIStream
from streamPAMI.frequentPattern.closed.Moment import Moment
from streamPAMI.frequentPattern.maximal.DSTreeMaximal import DSTreeMaximal
from streamPAMI.frequentPattern.maximal.INSTANT import INSTANT
from streamPAMI.highUtilityPattern.basic.HUPMS import HUPMS


def main():
    transactions = pd.DataFrame({"Transactions": [["a", "b"], ["a", "b"], ["a"], ["a"]]})
    utilities = pd.DataFrame({"Transactions": [["a", "b"], ["a"]], "Utilities": [[3, 2], [3]]})
    frequent = {("a",): 4, ("b",): 2, ("a", "b"): 2}
    checks = [
        (FPStream(transactions, minSup=0.5, epsilon=0.2, batchSize=4), frequent),
        (DSTree(transactions, minSup=0.5, windowSize=1, batchSize=4), frequent),
        (LossyCounting(transactions, minSup=0.5, epsilon=0.25, batchSize=4), frequent),
        (MineSW(transactions, minSup=0.5, windowSize=2, batchSize=2), frequent),
        (Moment(transactions, minSup=0.5, windowSize=4, batchSize=2), {("a",): 4, ("a", "b"): 2}),
        (CFIStream(transactions, minSup=0.5, windowSize=4), {("a",): 4, ("a", "b"): 2}),
        (DSTreeMaximal(transactions, minSup=0.5, windowSize=1, batchSize=4), {("a", "b"): 2}),
        (INSTANT(transactions, minSup=2, batchSize=4), {("a", "b"): None}),
        (HUPMS(utilities, minUtil=0.5, windowSize=1, batchSize=2), {("a",): 6, ("a", "b"): 5}),
    ]
    print(f"streamPAMI {__version__}")
    for miner, expected in checks:
        name = type(miner).__name__
        patterns = miner.mine().getPatterns()
        if patterns != expected:
            raise RuntimeError(f"{name} returned {patterns!r}, expected {expected!r}")
        print(f"{name} OK")


if __name__ == "__main__":
    main()
