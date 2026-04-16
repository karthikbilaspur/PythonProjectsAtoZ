"""
Part of stats package: Mean calculations
Explanation: Separate module for mean-related functions. Keeping related code together
makes packages maintainable. mean is arithmetic mean. weighted_mean handles weights.
Both validate input: empty list raises error instead of crashing on division by zero.
"""
def mean(data):
    # Arithmetic mean with validation
    if not data:
        raise ValueError("mean() requires at least one data point")
    if not all(isinstance(x, (int, float)) for x in data):
        raise TypeError("All elements must be numbers")
    return sum(data) / len(data)

def weighted_mean(data, weights):
    # Weighted average: sum(value*weight) / sum(weights)
    if len(data)!= len(weights):
        raise ValueError("Data and weights must have same length")
    if not data:
        raise ValueError("Cannot compute weighted mean of empty data")
    if sum(weights) == 0:
        raise ValueError("Sum of weights cannot be zero")
    total = sum(d * w for d, w in zip(data, weights))
    return total / sum(weights)