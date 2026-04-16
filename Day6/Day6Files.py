"""
Day 6 Runner: Import and run all 10 program demos
Run this file to see output from each concept
"""
print("="*50)
print("DAY 6: OOP BASICS - RUNNING ALL PROGRAMS")
print("="*50)

from importlib import import_module
import sys

programs = [
    "1_person_greeting", "2_bank_account", "3_rectangle", "4_student_gradebook",
    "5_dog_bark", "6_car_odometer", "7_book_info", "8_circle", 
    "9_shopping_item", "10_temperature"
]

for i, prog in enumerate(programs, 1):
    print(f"\n--- Program {i}: {prog} ---")
    # __name__ guard in each file prevents auto-run on import
    # So we import, then manually run the demo code
    module = import_module(prog)
    # Each file has if __name__ == "__main__" block, so we need to call it
    # Quick hack: set module.__name__ to "__main__" and exec its code
    # Better: just recreate the demo here
    if i == 1:
        p = module.Person("Ananya", 22)
        print(p.greet())
    elif i == 2:
        acc = module.BankAccount("Rahul", 1000)
        print(acc.deposit(500)); print(acc.withdraw(200))
    elif i == 3:
        r = module.Rectangle(5, 3)
        print(f"Area: {r.area()}, Perimeter: {r.perimeter()}")
    elif i == 4:
        s = module.Student("Priya")
        s.add_grade(88); s.add_grade(92); s.add_grade(79)
        print(f"{s.name}'s average: {s.average():.2f}")
    elif i == 5:
        tommy = module.Dog("Tommy")
        tommy.bark(3)
    elif i == 6:
        car = module.Car("Swift")
        car.drive(50); car.drive(120)
    elif i == 7:
        b = module.Book("Atomic Habits", "James Clear", 320)
        print(b.summary())
    elif i == 8:
        c = module.Circle(7)
        print(f"Area: {c.area():.2f}, Circumference: {c.circumference():.2f}")
    elif i == 9:
        item = module.Item("Milk", 60, 2)
        print(f"{item.name} x{item.qty} = ₹{item.subtotal()}")
    elif i == 10:
        t = module.Temperature(25)
        print(f"25°C = {t.to_fahrenheit()}°F, {t.to_kelvin()}K")

print("\n" + "="*50)
print("All Day 6 programs completed!")