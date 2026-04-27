#!/usr/bin/env python3
"""
Calculator functions with pytest unit tests
Run: pytest 127_unit_testing_basics.py -v
Run with coverage: pytest 127_unit_testing_basics.py --cov --cov-report=term-missing
"""

import pytest
import math

# ==================== Calculator Functions ====================

def add(a, b):
    """Add two numbers"""
    return a + b

def subtract(a, b):
    """Subtract b from a"""
    return a - b

def multiply(a, b):
    """Multiply two numbers"""
    return a * b

def divide(a, b):
    """Divide a by b. Raises ZeroDivisionError if b is 0"""
    if b == 0:
        raise ZeroDivisionError("Cannot divide by zero")
    return a / b

def power(base, exp):
    """Raise base to the power of exp"""
    return base ** exp

def sqrt(n):
    """Square root. Raises ValueError for negative input"""
    if n < 0:
        raise ValueError("Cannot take sqrt of negative number")
    return math.sqrt(n)

def percentage(part, whole):
    """Calculate what percentage 'part' is of 'whole'"""
    if whole == 0:
        raise ZeroDivisionError("Whole cannot be zero")
    return (part / whole) * 100

# ==================== Pytest Unit Tests ====================

class TestAdd:
    """Tests for add function"""
    
    def test_add_positive_numbers(self):
        assert add(2, 3) == 5
        assert add(10, 20) == 30
    
    def test_add_negative_numbers(self):
        assert add(-1, -1) == -2
        assert add(-5, 3) == -2
    
    def test_add_floats(self):
        assert add(2.5, 3.1) == pytest.approx(5.6)
        assert add(0.1, 0.2) == pytest.approx(0.3)  # Handles float precision
    
    def test_add_zero(self):
        assert add(0, 5) == 5
        assert add(5, 0) == 5
        assert add(0, 0) == 0

class TestSubtract:
    """Tests for subtract function"""
    
    def test_subtract_positive(self):
        assert subtract(10, 3) == 7
        assert subtract(3, 10) == -7
    
    def test_subtract_negative(self):
        assert subtract(-5, -3) == -2
        assert subtract(-5, 3) == -8
    
    def test_subtract_floats(self):
        assert subtract(5.5, 2.2) == pytest.approx(3.3)

class TestMultiply:
    """Tests for multiply function"""
    
    def test_multiply_positive(self):
        assert multiply(3, 4) == 12
        assert multiply(7, 8) == 56
    
    def test_multiply_by_zero(self):
        assert multiply(5, 0) == 0
        assert multiply(0, 5) == 0
    
    def test_multiply_negative(self):
        assert multiply(-3, 4) == -12
        assert multiply(-3, -4) == 12
    
    def test_multiply_floats(self):
        assert multiply(2.5, 4) == 10.0
        assert multiply(1.5, 1.5) == pytest.approx(2.25)

class TestDivide:
    """Tests for divide function"""
    
    def test_divide_positive(self):
        assert divide(10, 2) == 5
        assert divide(9, 3) == 3
    
    def test_divide_negative(self):
        assert divide(-10, 2) == -5
        assert divide(-10, -2) == 5
    
    def test_divide_floats(self):
        assert divide(5, 2) == 2.5
        assert divide(1, 3) == pytest.approx(0.3333333)
    
    def test_divide_by_zero_raises(self):
        with pytest.raises(ZeroDivisionError, match="Cannot divide by zero"):
            divide(10, 0)
    
    def test_divide_zero_by_number(self):
        assert divide(0, 5) == 0

class TestPower:
    """Tests for power function"""
    
    def test_power_positive(self):
        assert power(2, 3) == 8
        assert power(5, 2) == 25
    
    def test_power_zero_exponent(self):
        assert power(5, 0) == 1
        assert power(0, 0) == 1
    
    def test_power_negative_exponent(self):
        assert power(2, -2) == 0.25
        assert power(10, -1) == 0.1
    
    def test_power_negative_base(self):
        assert power(-2, 3) == -8
        assert power(-2, 2) == 4

class TestSqrt:
    """Tests for sqrt function"""
    
    def test_sqrt_perfect_squares(self):
        assert sqrt(4) == 2
        assert sqrt(9) == 3
        assert sqrt(0) == 0
    
    def test_sqrt_floats(self):
        assert sqrt(2) == pytest.approx(1.4142135)
        assert sqrt(0.25) == 0.5
    
    def test_sqrt_negative_raises(self):
        with pytest.raises(ValueError, match="Cannot take sqrt of negative number"):
            sqrt(-1)
        with pytest.raises(ValueError):
            sqrt(-100)

class TestPercentage:
    """Tests for percentage function"""
    
    def test_percentage_basic(self):
        assert percentage(50, 100) == 50.0
        assert percentage(25, 100) == 25.0
        assert percentage(1, 4) == 25.0
    
    def test_percentage_over_100(self):
        assert percentage(150, 100) == 150.0
        assert percentage(200, 50) == 400.0
    
    def test_percentage_zero_part(self):
        assert percentage(0, 100) == 0.0
    
    def test_percentage_zero_whole_raises(self):
        with pytest.raises(ZeroDivisionError, match="Whole cannot be zero"):
            percentage(50, 0)
    
    def test_percentage_floats(self):
        assert percentage(1, 3) == pytest.approx(33.333333)

# ==================== Parametrized Tests ====================

@pytest.mark.parametrize("a, b, expected", [
    (1, 2, 3),
    (0, 0, 0),
    (-1, 1, 0),
    (100, 200, 300),
    (2.5, 3.5, 6.0),
])
def test_add_parametrized(a, b, expected):
    """One test function checks multiple add cases"""
    assert add(a, b) == pytest.approx(expected)

@pytest.mark.parametrize("a, b", [
    (10, 0),
    (0, 0),
    (-5, 0),
])
def test_divide_by_zero_parametrized(a, b):
    """Check divide by zero for multiple inputs"""
    with pytest.raises(ZeroDivisionError):
        divide(a, b)

# ==================== Fixtures Example ====================

@pytest.fixture
def basic_calc_pairs():
    """Fixture providing test data"""
    return [(2, 3), (10, 5), (-1, 1)]

def test_add_with_fixture(basic_calc_pairs):
    """Example using a fixture"""
    for a, b in basic_calc_pairs:
        result = add(a, b)
        assert isinstance(result, (int, float))
        assert result == a + b