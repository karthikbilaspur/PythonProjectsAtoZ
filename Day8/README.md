# Day 8: OOP Advanced in Python

## Topics Covered
This day covers advanced OOP for robust class design:
1. **Encapsulation**: Hide data with _var convention
2. **@property**: Getter method accessed like attribute
3. **@property.setter**: Control how attributes are set + validation
4. **Read-only Properties**: Getter without setter
5. **@classmethod**: Methods that take cls, not self. Used for alternate constructors
6. **@staticmethod**: Utilities grouped in class, no self or cls
7. **Class Variables**: Data shared by all instances
8. **Singleton Pattern**: Ensure only one instance exists

## Files
| File | Concept | What It Does |
| --- | --- | --- |
| 1_password_property.py | @property setter | Validates password length |
| 2_temperature_validation.py | Setter guard | Prevents temp below absolute zero |
| 3_employee_classmethod.py | @classmethod + class var | from_string constructor, count employees |
| 4_math_staticmethod.py | @staticmethod | is_prime, factorial utilities |
| 5_circle_from_diameter.py | @classmethod factory | Build Circle from diameter |
| 6_bank_readonly_balance.py | Read-only property | balance readable, not writable |
| 7_student_grade_guard.py | Range validation | Grade must be 0-100 |
| 8_singleton_logger.py | Singleton | Only one Logger instance ever |
| 9_date_staticmethod.py | Static validator | Check date string format |
| 10_product_tax_property.py | Computed property | price_with_tax auto-calculates |
| Day8Files.py | Runner | Imports and demos all 10 programs |

## How to Run
1. Run any single file: `python 1_password_property.py`
2. Run everything: `python Day8Files.py`

## Key Takeaways
1. Use _var for "private" attributes. @property to control access.
2. Setters validate data before storing. Keep objects in valid state.
3. @classmethod for alternate constructors and class-level ops. First arg is cls.
4. @staticmethod for utilities related to class but needing no state.
5. Class variables shared by all instances. Instance vars unique per object.
6. Computed properties replace storing derived data. Calculate on demand.

Next: Day 9 covers functional Python: lambda, map, filter, reduce, comprehensions.