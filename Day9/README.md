# Day 9: Functional Python

## Topics Covered
This day covers functional programming tools in Python:
1. **First-Class Functions**: Functions as arguments and return values
2. **lambda**: Anonymous inline functions
3. **map**: Transform each element: map(func, iterable)
4. **filter**: Keep elements matching condition: filter(func, iterable)
5. **functools.reduce**: Accumulate iterable to single value
6. **zip**: Pair iterables element-wise
7. **any/all**: Check if any or all elements are True
8. **Comprehensions**: List, dict, set comprehensions for transformation
9. **Higher-Order Functions**: Functions that take/return other functions
10. **functools.partial**: Pre-fill function arguments
11. **Closures**: Inner function remembers outer scope

## Files
| File | Concept | What It Does |
| --- | --- | --- |
| 1_data_pipeline.py | map+filter+reduce | Chain to sum salaries of high earners |
| 2_word_frequency.py | reduce+comprehension | Build freq dict, filter common words |
| 3_student_report.py | map+filter+any/all+zip | Calc averages, find honors, check pass |
| 4_shopping_cart_tax.py | Nested map+reduce | Subtotals, add GST, grand total |
| 5_log_parser.py | filter+map pipeline | Extract recent ERROR logs |
| 6_nested_flatten.py | Comprehensions+reduce | Flatten, unique, product, squares |
| 7_function_composer.py | Higher-order+reduce | Compose functions into pipeline |
| 8_csv_transform.py | map+filter ETL | Clean user data, reshape fields |
| 9_partial_config.py | partial+map | Pre-configured greeter functions |
| 10_memoized_fib.py | Closure+memoization | Cache fib results for speed |
| Day9Files.py | Runner | Imports and demos all 10 programs |

## How to Run
1. Run any single file: `python 1_data_pipeline.py`
2. Run everything: `python Day9Files.py`

## Key Takeaways
1. map/filter/reduce replace for-loops for data transformation.
2. lambda = quick inline function. Use for simple one-liners only.
3. reduce accumulates: list to single value. Start with initial value.
4. Comprehensions are Pythonic map+filter. Often more readable.
5. Functions are objects: pass them, return them, store in lists.
6. partial creates specialized functions from general ones.
7. Closures let inner functions remember outer variables. Used for decorators.

Next: Day 10 covers modules, packages, __name__, imports, and project structure.