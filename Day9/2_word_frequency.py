"""
Day 9 Program 2: reduce to Build Frequency Dict + Comprehensions
Explanation: reduce accumulates state. We start with empty dict {}. For each word,
lambda updates count. dict.get(word, 0) handles first occurrence. Then dict comprehension
filters to words used > 2 times. Shows reduce for aggregation, comprehension for filtering.
"""
from functools import reduce

text = """python is great python is fun python powers data science
data is everywhere python and data go together science is cool"""

def word_freq_analysis(text):
    words = text.lower().split()
    # reduce builds frequency dict
    freq = reduce(
        lambda d, w: {**d, w: d.get(w, 0) + 1}, # spread old dict, update count
        words,
        {} # start with empty dict
    )
    # dict comprehension keeps only frequent words
    common = {w: c for w, c in freq.items() if c > 2}
    return freq, common

if __name__ == "__main__":
    all_freq, common_words = word_freq_analysis(text)
    print(f"All frequencies: {all_freq}")
    print(f"Common words >2 times: {common_words}")