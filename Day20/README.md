# Day 20: Math, Stats & Random

**Focus**: Numbers beyond `+ - * /`. Statistics, precision, randomness.

## Core Modules

| Module | Use Case |
| --- | --- |
| `math` | sqrt, log, trig, constants |
| `statistics` | mean, median, stdev, quantiles |
| `decimal` | Precise base-10 math for money |
| `fractions` | Exact rational numbers |
| `random` | shuffle, choice, seed, distributions |
| `secrets` | Cryptographically safe random |

## Programs

| File | Concept | Example |
| --- | --- | --- |
| 01_stats_basic.py | statistics.mean | `python 01_stats_basic.py numbers.txt` |
| 02_histogram.py | Counter | `python 02_histogram.py scores.txt` |
| 03_correlation.py | statistics.correlation | `python 03_correlation.py data.csv x y` |
| 04_money_decimal.py | Decimal | `python 04_money_decimal.py 0.1 0.2` |
| 05_fraction.py | Fraction | `python 05_fraction.py 0.75` |
| 06_dice_roll.py | random.randint | `python 06_dice_roll.py 2d6 --seed 42` |
| 07_shuffle.py | random.shuffle | `python 07_shuffle.py names.txt` |
| 08_password.py | secrets.choice | `python 08_password.py 16` |
| 09_sample.py | random.sample | `python 09_sample.py data.csv 100` |
| 10_normal_dist.py | random.gauss | `python 10_normal_dist.py 0 1 1000` |
| 11_percentile.py | statistics.quantiles | `python 11_percentile.py nums.txt 25 50 75` |
| 12_mean_median_mode.py | mode | `python 12_mean_median_mode.py nums.txt` |
| 13_stddev.py | stdev vs pstdev | `python 13_stddev.py nums.txt` |
| 14_random_choice.py | random.choices | `python 14_random_choice.py '{"a":5,"b":2}'` |
| 15_seed_demo.py | random.seed | `python 15_seed_demo.py 42` |
