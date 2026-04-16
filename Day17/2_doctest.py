#!/usr/bin/env python3
"""Doctest example - tests in docstrings"""
def multiply(a, b):
    """
    Multiply two numbers.

    >>> multiply(3, 4)
    12
    >>> multiply(-1, 5)
    -5
    """
    return a * b

if __name__ == "__main__":
    import doctest
    doctest.testmod()