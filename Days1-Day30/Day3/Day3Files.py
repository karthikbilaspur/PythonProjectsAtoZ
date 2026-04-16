import subprocess
import sys
import os

PROGRAMS = [
    "01_try_except.py",
    "02_multiple_exceptions.py",
    "03_datetime_basic.py",
    "04_age_calculator.py",
    "05_math_module.py",
    "06_class_basic.py",
    "07_class_rectangle.py",
    "08_tuple_unpacking.py",
    "09_set_operations.py",
    "10_args_kwargs.py",
    "11_list_sort_key.py",
    "12_binary_search.py",
    "13_countdown_timer.py",
    "14_random_choice.py",
    "15_email_validator.py"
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
    print("Running all 15 Day 3 Python programs")
    print("Note: Programs with input() will pause for your input")
    
    for program in PROGRAMS:
        run_program(program)
    
    print(f"\n{'='*50}")
    print("Day 3 complete!")
    print('='*50)

if __name__ == "__main__":
    main()