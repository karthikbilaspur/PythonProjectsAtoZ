import subprocess
import sys
import os

PROGRAMS = [
    "01_os_basics.py",
    "02_path_join.py",
    "03_write_append_file.py",
    "04_read_lines.py",
    "05_csv_read_write.py",
    "06_json_read_write.py",
    "07_enumerate_zip.py",
    "08_map_filter.py",
    "09_lambda_sort.py",
    "10_dict_methods.py",
    "11_list_methods.py",
    "12_recursion_factorial.py",
    "13_recursion_fibonacci.py",
    "14_command_line_args.py",
    "15_simple_decorator.py"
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
    print("Running all 15 Day 4 Python programs")
    print("Note: Programs with input() will pause for your input")
    
    for program in PROGRAMS:
        run_program(program)
    
    print(f"\n{'='*50}")
    print("Day 4 complete!")
    print('='*50)

if __name__ == "__main__":
    main()