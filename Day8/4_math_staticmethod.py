"""
Day 8 Program 4: @staticmethod for Utilities
Explanation: @staticmethod has no self or cls. It's just a function inside a class for
namespacing. Use it for utilities related to the class but needing no instance data.
is_prime doesn't need a Math object. Grouping it in Math class keeps code organized.
"""
class Math:
    @staticmethod
    def is_prime(n):
        # No self, no cls. Can't access instance or class data.
        if n < 2:
            return False
        for i in range(2, int(n**0.5) + 1):
            if n % i == 0:
                return False
        return True

    @staticmethod
    def factorial(n):
        if n == 0:
            return 1
        result = 1
        for i in range(1, n + 1):
            result *= i
        return result

if __name__ == "__main__":
    print(Math.is_prime(17)) # Call on class directly
    print(Math.factorial(5)) # No object needed
    m = Math() # Can call on instance too, but pointless
    print(m.is_prime(10))