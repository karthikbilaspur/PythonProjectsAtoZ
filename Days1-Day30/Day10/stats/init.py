"""
Day 10 Program 2: Package Init File
Explanation: __init__.py makes 'stats' a package. We can control what gets exposed
when someone does 'from stats import *' using __all__. We also import key functions
here so users can do 'from stats import mean' instead of 'from stats.mean import mean'.
This is the public API of your package.
"""
from.mean import mean, weighted_mean
from.median import median, mode
from.stddev import std_dev, variance

__all__ = ["mean", "weighted_mean", "median", "mode", "std_dev", "variance"]
__version__ = "0.1.0"