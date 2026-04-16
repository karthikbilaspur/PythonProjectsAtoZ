"""
Day 10 Runner: Import and run all 10 program demos
Run this file to see output from each modules/packages concept
"""
print("="*50)
print("DAY 10: MODULES & PACKAGES - RUNNING ALL PROGRAMS")
print("="*50)

import importlib
import os

programs = [
    "dice", "config_loader", "csv_utils", "file_utils",
    "calculator", "date_utils", "api_demo"
]

for i, prog in enumerate(programs, 1):
    print(f"\n--- Program {i}: {prog} ---")
    try:
        module = importlib.import_module(prog)
        if i == 1:
            print(f"Roll 2d6: {module.roll(6, 2)}")
            val, rolls = module.advantage_roll()
            print(f"Advantage: {rolls} -> {val}")
        elif i == 2:
            cfg = module.load_config("nonexistent.json")
            print(f"Loaded port: {cfg['port']}")
        elif i == 3:
            data = [{"name":"A","city":"Blr","sales":100},{"name":"B","city":"Blr","sales":200}]
            print(module.summarize_csv(data, "city", "sales"))
        elif i == 4:
            print(f"Python files: {len(module.list_files('.', '.py'))}")
        elif i == 5:
            print(f"5 add 3 = {module.calculate('add', 5, 3)}")
        elif i == 6:
            print(f"Days to 2027: {module.days_until('2027-01-01')}")
        elif i == 7:
            print(module.get_joke())
    except Exception as e:
        print(f"Skip {prog}: {e}")

print("\n" + "="*50)
print("All Day 10 programs completed!")
print("Note: For stats package and project/, run files individually to see structure.")