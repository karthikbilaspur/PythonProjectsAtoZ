import subprocess
import sys
import os

# List of all program files in order - fixed typos
PROGRAMS = [
    "01_hello.py",
    "02_calculator.py", 
    "03_even_odd.py",
    "04_factorial.py",
    "05_fibonacci.py",
    "06_largest_number.py",
    "07_leap.py",
    "08_multiplication.py",
    "09_numbers.py",
    "010_palindrome.py",
    "011_prime.py",
    "012_string.py",
    "013_sum_of_list_digits.py",
    "014_swap_elements.py",
    "015_vowels.py"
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
    print("Running all 15 basic Python programs")
    print("Note: Programs with input() will pause for your input")
    
    for program in PROGRAMS:
        run_program(program)
    
    print(f"\n{'='*50}")
    print("All programs completed!")
    print('='*50)

if __name__ == "__main__":
    main()