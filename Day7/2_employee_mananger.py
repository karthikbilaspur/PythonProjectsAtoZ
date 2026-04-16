"""
Day 7 Program 2: super() and Method Overriding
Explanation: Manager is a special type of Employee. It inherits __init__ and salary from Employee
but adds bonus. We use super().__init__ to call the parent constructor so we don't repeat code.
total_pay() is overridden to include bonus. super() lets us reuse parent logic.
"""

class Employee:
    def __init__(self, name, salary):
        self.name = name
        self.salary = salary

    def total_pay(self):
        return self.salary # Base behavior: pay = salary

class Manager(Employee): # Manager inherits all of Employee
    def __init__(self, name, salary, bonus):
        super().__init__(name, salary) # Call parent __init__ to set name, salary
        self.bonus = bonus # Add new attribute only for Manager

    def total_pay(self): # Override parent method
        # super().total_pay() gets base salary, then we add bonus
        return super().total_pay() + self.bonus

if __name__ == "__main__":
    e = Employee("Arjun", 50000)
    m = Manager("Neha", 80000, 20000)
    print(f"{e.name} pay: {e.total_pay()}")
    print(f"{m.name} pay: {m.total_pay()}")