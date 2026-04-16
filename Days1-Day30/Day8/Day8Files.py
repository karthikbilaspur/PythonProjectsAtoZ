"""
Day 8 Runner: Import and run all 10 program demos
Run this file to see output from each advanced OOP concept
"""
print("="*50)
print("DAY 8: OOP ADVANCED - RUNNING ALL PROGRAMS")
print("="*50)

import importlib

programs = [
    "1_password_property", "2_temperature_validation", "3_employee_classmethod",
    "4_math_staticmethod", "5_circle_from_diameter", "6_bank_readonly_balance",
    "7_student_grade_guard", "8_singleton_logger", "9_date_staticmethod",
    "10_product_tax_property"
]

for i, prog in enumerate(programs, 1):
    print(f"\n--- Program {i}: {prog} ---")
    module = importlib.import_module(prog)

    if i == 1:
        u = module.User("dev"); u.password = "secure123"; print(u.password)
    elif i == 2:
        t = module.Temperature(25); print(f"{t.celsius}C = {t.to_fahrenheit()}F")
    elif i == 3:
        e1 = module.Employee("Arjun", 28, 60000)
        e2 = module.Employee.from_string("Neha-32-80000")
        print(f"Total: {module.Employee.total_employees()}")
    elif i == 4:
        print(module.Math.is_prime(17)); print(module.Math.factorial(5))
    elif i == 5:
        c1, c2 = module.Circle(5), module.Circle.from_diameter(10)
        print(f"c1: {c1.area():.2f}, c2: {c2.area():.2f}")
    elif i == 6:
        acc = module.BankAccount("Riya", 1000); acc.deposit(500)
        print(acc.balance)
    elif i == 7:
        s = module.Student("Kabir", 88); s.grade = 95
        print(f"{s.name}: {s.grade}")
    elif i == 8:
        log1, log2 = module.Logger.get_instance(), module.Logger.get_instance()
        print(log1 is log2); log1.log("Test"); print(log2.logs)
    elif i == 9:
        print(module.Date.is_valid("2026-04-09")); print(module.Date(2026,4,9))
    elif i == 10:
        p = module.Product("Laptop", 50000)
        print(f"Base: {p.price}, GST: {p.price_with_tax}")

print("\n" + "="*50)
print("All Day 8 programs completed!")