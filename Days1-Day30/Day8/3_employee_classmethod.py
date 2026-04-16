"""
Day 8 Program 3: Class Variable + @classmethod Constructor
Explanation: count is a class variable, shared by all Employee objects. @classmethod
takes cls not self. from_string is an alternate constructor. It parses "John-30-50000"
and calls cls(...) to create Employee. Class methods are for things about the class,
not a specific instance.
"""
class Employee:
    count = 0 # Class variable: shared across all instances

    def __init__(self, name, age, salary):
        self.name = name
        self.age = age
        self.salary = salary
        Employee.count += 1 # Access class var via ClassName

    @classmethod
    def from_string(cls, emp_str):
        # cls is Employee. Alternative constructor.
        name, age, salary = emp_str.split("-")
        return cls(name, int(age), int(salary)) # Calls __init__

    @classmethod
    def total_employees(cls):
        return cls.count # Access class variable via cls

if __name__ == "__main__":
    e1 = Employee("Arjun", 28, 60000)
    e2 = Employee.from_string("Neha-32-80000") # Use classmethod to build
    print(f"Total: {Employee.total_employees()}") # 2