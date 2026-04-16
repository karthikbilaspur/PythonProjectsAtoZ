import subprocess
import sys
import os

PROGRAMS = [
    "01_collections_counter.py",
    "02_defaultdict.py",
    "03_namedtuple.py",
    "04_itertools_combinations.py",
    "05_itertools_product.py",
    "06_dict_comprehension.py",
    "07_set_comprehension.py",
    "08_generator_expression.py",
    "09_generator_function.py",
    "10_all_any.py",
    "11_unpacking.py",
    "12_regex_search.py",
    "13_regex_findall.py",
    "14_regex_sub.py",
    "15_context_manager.py"
]

def run_program(filename):
    """Run a single Python file and handle errors gracefully"""
    if not os.path.exists(filename):
        print(f"❌ {filename} not found - skipping")
        return
    
    print(f"\n{'='*50}")
    print(f"Running: {filename}")
    print('='*50)
    
    try:
        result = subprocess.run([sys.executable, filename], check=False)
        if result.returncode != 0:
            print(f"⚠️ {filename} exited with code {result.returncode}")
    except Exception as e:
        print(f"❌ Error running {filename}: {e}")
    
    input("\nPress Enter to continue to next program...")

def main():
    print("Running all 15 Day 5 Python programs")
    print("Note: Programs with input() will pause for your input")
    
    for program in PROGRAMS:
        run_program(program)
    
    print(f"\n{'='*50}")
    print("Day 5 complete!")
    print('='*50)

if __name__ == "__main__":
    main()