def fib(n):
    """
    Return nth Fibonacci number.

    >>> fib(0)
    0
    >>> fib(1)
    1
    >>> fib(10)
    55
    """
    a, b = 0, 1
    for _ in range(n):
        a, b = b, a + b
    return a

if __name__ == "__main__":
    import doctest
    doctest.testmod()