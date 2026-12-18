streamPAMI documentation
========================

streamPAMI is a Python library for mining frequent, closed, maximal and high-utility
patterns in transaction streams. It is developed at the University of Aizu
under Prof. Rage Uday Kiran.

Start with a small example, then choose a miner based on the patterns you
need and how much of the stream you want to query.

.. toctree::
   :maxdepth: 2
   :caption: Using streamPAMI

   gettingStarted
   choosingAnAlgorithm

.. toctree::
   :maxdepth: 2
   :caption: Algorithms

   frequentPattern/basic/FPStream
   frequentPattern/basic/DSTree
   frequentPattern/basic/LossyCounting
   frequentPattern/basic/MineSW
   frequentPattern/closed/Moment
   frequentPattern/closed/CFIStream
   frequentPattern/maximal/DSTreeMaximal
   frequentPattern/maximal/INSTANT
   highUtilityPattern/basic/HUPMS

.. toctree::
   :maxdepth: 2
   :caption: Reference

   api
   releasing
   building-docs
