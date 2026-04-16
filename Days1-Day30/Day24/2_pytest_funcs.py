import pytest

def factorial(n):
    if n < 0:
        raise ValueError("negative")
    res = 1
    for i in range(2, n + 1):
        res *= i
    return res

def test_factorial_basic():
    assert factorial(0) == 1
    assert factorial(5) == 120

@pytest.mark.parametrize("n,expected", [
    (0, 1),
    (1, 1),
    (3, 6),
    (5, 120),
])
def test_factorial_param(n, expected):
    assert factorial(n) == expected

def test_factorial_error():
    with pytest.raises(ValueError):
        factorial(-1)