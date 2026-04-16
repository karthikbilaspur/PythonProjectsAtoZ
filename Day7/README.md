# Day 7: OOP Intermediate in Python

## Topics Covered
This day covers intermediate OOP concepts:
1. **Inheritance**: Child classes extend parent classes
2. **`super()`**: Call parent methods from child class
3. **Method Overriding**: Child class replaces parent method
4. **Polymorphism**: Same method name, different behavior per class
5. **Dunder Methods**: `__str__`, `__repr__`, `__eq__`, `__add__`, `__lt__`, `__iter__`, `__next__`

## Files
| File | Concept | What It Does |
| --- | --- | --- |
| 1_animal_sounds.py | Inheritance + Polymorphism | Dog/Cat override Animal.speak() |
| 2_employee_manager.py | super() + Overriding | Manager extends Employee with bonus |
| 3_vector_add.py | __add__ | Makes + operator work for Vector2D |
| 4_card_str_repr.py | __str__ vs __repr__ | User vs developer string formats |
| 5_shape_polymorphism.py | Polymorphism | Different shapes, same area() interface |
| 6_savings_account.py | Inherited rules | Savings adds min_balance check |
| 7_song_eq.py | __eq__ | Custom equality for Song objects |
| 8_countdown_iter.py | __iter__ __next__ | Make class work in for loops |
| 9_user_admin.py | Permission override | Admin can_delete, User cannot |
| 10_file_lt.py | __lt__ | Sort File objects by size |
| Day7Files.py | Runner | Imports and demos all 10 programs |

## How to Run
1. Run any single file: `python 1_animal_sounds.py`
2. Run everything: `python Day7Files.py`

## Key Takeaways
1. Inheritance = "is-a" relationship. Manager is an Employee.
2. `super()` avoids repeating parent code. DRY principle.
3. Polymorphism = write code for base type, works with all subtypes.
4. Dunder methods make your objects work with Python syntax: +, ==, <, print(), for.
5. Override methods to specialize behavior. Keep common code in base class.

Next: Day 8 covers @property, @classmethod, @staticmethod, and encapsulation.