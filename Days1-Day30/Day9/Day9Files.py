"""
Day 9 Runner: Import and run all 10 program demos
Run this file to see output from each functional Python concept
"""
print("="*50)
print("DAY 9: FUNCTIONAL PYTHON - RUNNING ALL PROGRAMS")
print("="*50)

import importlib
from datetime import datetime

programs = [
    "1_data_pipeline", "2_word_frequency", "3_student_report", "4_shopping_cart_tax",
    "5_log_parser", "6_nested_flatten", "7_function_composer", "8_csv_transform",
    "9_partial_config", "10_memoized_fib"
]

for i, prog in enumerate(programs, 1):
    print(f"\n--- Program {i}: {prog} ---")
    module = importlib.import_module(prog)

    if i == 1:
        print(f"Total payroll: ₹{module.run_pipeline()}")
    elif i == 2:
        _, common = module.word_freq_analysis(module.text)
        print(f"Common words: {common}")
    elif i == 3:
        avgs, honors, _, _ = module.generate_report(module.students, module.grades)
        print(f"Honors: {honors}")
    elif i == 4:
        _, _, total = module.calculate_bill(module.cart)
        print(f"Grand Total: ₹{total}")
    elif i == 5:
        errs = module.parse_errors(module.logs)
        print(f"Recent errors: {len(errs)}")
    elif i == 6:
        _, uniq, prod, _ = module.process_nested(module.nested)
        print(f"Uniques: {uniq}, Product: {prod}")
    elif i == 7:
        p = module.compose(module.to_str, module.square, module.double, module.add10)
        print(p(5))
    elif i == 8:
        res = module.transform_users(module.users)
        print(res)
    elif i == 9:
        names = ["Arjun", "Priya"]
        results = module.greet_all(names, module.build_greeters())
        print(results[0])
    elif i == 10:
        nums = range(30, 33)
        res = list(map(module.fib_fast, nums))
        print(list(zip(nums, res)))

print("\n" + "="*50)
print("All Day 9 programs completed!")
