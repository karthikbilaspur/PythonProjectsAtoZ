# Day 6: OOP Basics in Python

## Topics Covered
This day covers the fundamentals of Object-Oriented Programming:
1. **Classes and Objects**: Blueprint vs instance
2. **`__init__` Constructor**: Setting up object state when created
3. **Instance Attributes**: Data unique to each object via `self`
4. **Instance Methods**: Functions that belong to the object and use `self`
5. **State Management**: Objects remember and update their own data

## Files
| File | Concept | What It Does |
| --- | --- | --- |
| 1_person_greeting.py | Basic class + method | Create Person, print greeting |
| 2_bank_account.py | State + validation | Deposit/withdraw with balance checks |
| 3_rectangle.py | Computed properties | Area/perimeter calculated from attributes |
| 4_student_gradebook.py | List attributes | Store multiple grades, calculate average |
| 5_dog_bark.py | Method parameters | Pass arguments to methods besides self |
| 6_car_odometer.py | Mutable state | Odometer increases with each drive() call |
| 7_book_info.py | Data container | Simple class to group related data |
| 8_circle.py | Using imports | Combine class with math module |
| 9_shopping_item.py | Real-world modeling | Item calculates its own subtotal |
| 10_temperature.py | Data conversions | Store one unit, convert to others |
| Day6Files.py | Runner | Imports and demos all 10 programs at once |

## How to Run
1. Run any single file: `python 1_person_greeting.py`
2. Run everything: `python Day6Files.py`

## Key Takeaways
1. `class` defines a blueprint. `object = Class()` creates an instance.
2. `__init__` runs on creation. `self` refers to that specific instance.
3. Attributes store data. Methods define behavior.
4. Objects bundle data + functions that operate on that data.

Next: Day 7 covers inheritance, `super()`, and dunder methods like `__str__`.