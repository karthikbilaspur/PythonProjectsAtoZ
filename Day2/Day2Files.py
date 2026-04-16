import subprocess
import sys
import os

# List of all Day 2 program files in order
PROGRAMS = [
    "01_functions_basic.py",
    "02_list_operations.py",
    "03_list_comprehension.py",
    "04_string_methods.py",
    "05_dictionary_basics.py",
    "06_count_characters.py",
    "07_guessing_game.py",
    "08_temperature_converter.py",
    "09_remove_duplicates.py",
    "10_sum_of_digits.py",
    "11_slice_examples.py",
    "12_find_second_largest.py",
    "13_file_write_read.py",
    "14_check_anagram.py",
    "15_simple_password_gen.py"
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
        # Use the same Python interpreter that's running this script
        result = subprocess.run([sys.executable, filename], check=False)
        if result.returncode != 0:
            print(f"⚠️ {filename} exited with code {result.returncode}")
    except Exception as e:
        print(f"❌ Error running {filename}: {e}")
    
    input("\nPress Enter to continue to next program...")

def main():
    print("Running all 15 Day 2 Python programs")
    print("Note: Programs with input() will pause for your input")
    
    for program in PROGRAMS:
        run_program(program)
    
    print(f"\n{'='*50}")
    print("Day 2 complete!")
    print('='*50)

if __name__ == "__main__":
    main()