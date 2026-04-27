import math
import os
import json
from datetime import datetime

HISTORY_FILE = "calc_history.json"
MEMORY_FILE = "calc_memory.txt"

class Calculator:
    """A full featured calculator with history and memory"""

    def __init__(self):
        self.memory = self.load_memory()
        self.history = self.load_history()
        self.last_result = 0

    def load_history(self):
        """Load calculation history from file"""
        if os.path.exists(HISTORY_FILE):
            try:
                with open(HISTORY_FILE, "r") as f:
                    return json.load(f)
            except json.JSONDecodeError:
                print("Warning: History file corrupted. Starting fresh.")
                return []
        return []

    def save_history(self):
        """Save history to JSON file"""
        with open(HISTORY_FILE, "w") as f:
            json.dump(self.history[-100:], f, indent=2) # keep last 100

    def load_memory(self):
        """Load memory value from file"""
        if os.path.exists(MEMORY_FILE):
            try:
                with open(MEMORY_FILE, "r") as f:
                    return float(f.read().strip())
            except (ValueError, IOError):
                return 0.0
        return 0.0

    def save_memory(self):
        """Save memory value to file"""
        with open(MEMORY_FILE, "w") as f:
            f.write(str(self.memory))

    def add_to_history(self, expression, result):
        """Add a calculation to history with timestamp"""
        entry = {
            "timestamp": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
            "expression": expression,
            "result": result
        }
        self.history.append(entry)
        self.save_history()
        self.last_result = result

    def display_menu(self):
        """Main menu"""
        print("\n" + "="*50)
        print(" PYTHON CALCULATOR DELUXE")
        print("="*50)
        print(f"Memory: {self.memory} | Last Result: {self.last_result}")
        print("-" * 50)
        print("1. Basic Math: +, -, *, /, //, %, **")
        print("2. Scientific: sqrt, sin, cos, tan, log, ln")
        print("3. Unit Tools: factorial, abs, round")
        print("4. Memory: M+, M-, MR, MC")
        print("5. Use Last Result in new calc")
        print("6. View History")
        print("7. Clear History")
        print("8. Expression Mode: type like '2+3*4'")
        print("9. Quit")
        print("="*50)

    def get_number(self, prompt="Enter number: "):
        """Safely get a number from user, allows 'ans' for last result"""
        while True:
            user_input = input(prompt).strip().lower()
            if user_input == "ans":
                return self.last_result
            if user_input == "mem":
                return self.memory
            try:
                return float(user_input)
            except ValueError:
                print("Invalid number. You can also type 'ans' or 'mem'. Try again.")

    def get_two_numbers(self):
        """Helper to get two numbers"""
        a = self.get_number("First number: ")
        b = self.get_number("Second number: ")
        return a, b

    # ---------------- Basic Operations ----------------
    def basic_math(self):
        """Menu for basic operations"""
        print("\n--- Basic Math ---")
        print("Operations: + - * / // % **")
        op = input("Choose operation: ").strip()

        if op not in ['+', '-', '*', '/', '//', '%', '**']:
            print("Invalid operation.")
            return

        a, b = self.get_two_numbers()
        expr = f"{a} {op} {b}"

        try:
            if op == '+':
                result = a + b
            elif op == '-':
                result = a - b
            elif op == '*':
                result = a * b
            elif op == '/':
                result = a / b
            elif op == '//':
                result = a // b
            elif op == '%':
                result = a % b
            elif op == '**':
                result = a ** b

            print(f"Result: {result}")
            self.add_to_history(expr, result)

        except ZeroDivisionError:
            print("Error: Cannot divide by zero.")
        except OverflowError:
            print("Error: Number too large.")

    # ---------------- Scientific Functions ----------------
    def scientific_math(self):
        """Menu for scientific functions"""
        print("\n--- Scientific Math ---")
        print("1. sqrt - Square root")
        print("2. sin - Sine, degrees")
        print("3. cos - Cosine, degrees")
        print("4. tan - Tangent, degrees")
        print("5. log - Log base 10")
        print("6. ln - Natural log")
        print("7. rad - Convert degrees to radians")
        print("8. deg - Convert radians to degrees")

        choice = input("Pick 1-8: ").strip()
        num = self.get_number("Enter number: ")

        try:
            if choice == "1":
                result = math.sqrt(num)
                expr = f"sqrt({num})"
            elif choice == "2":
                result = math.sin(math.radians(num))
                expr = f"sin({num}°)"
            elif choice == "3":
                result = math.cos(math.radians(num))
                expr = f"cos({num}°)"
            elif choice == "4":
                result = math.tan(math.radians(num))
                expr = f"tan({num}°)"
            elif choice == "5":
                result = math.log10(num)
                expr = f"log10({num})"
            elif choice == "6":
                result = math.log(num)
                expr = f"ln({num})"
            elif choice == "7":
                result = math.radians(num)
                expr = f"radians({num})"
            elif choice == "8":
                result = math.degrees(num)
                expr = f"degrees({num})"
            else:
                print("Invalid choice.")
                return

            print(f"Result: {result}")
            self.add_to_history(expr, result)

        except ValueError as e:
            print(f"Math Error: {e}")
        except OverflowError:
            print("Error: Number too large.")

    # ---------------- Utility Functions ----------------
    def utility_math(self):
        """Factorial, abs, round"""
        print("\n--- Utility Functions ---")
        print("1. factorial - n!")
        print("2. abs - Absolute value")
        print("3. round - Round to N decimals")

        choice = input("Pick 1-3: ").strip()

        try:
            if choice == "1":
                num = int(self.get_number("Enter integer: "))
                if num < 0:
                    print("Factorial not defined for negative numbers.")
                    return
                result = math.factorial(num)
                expr = f"{num}!"
            elif choice == "2":
                num = self.get_number("Enter number: ")
                result = abs(num)
                expr = f"abs({num})"
            elif choice == "3":
                num = self.get_number("Enter number: ")
                digits = int(self.get_number("Round to how many decimals: "))
                result = round(num, digits)
                expr = f"round({num}, {digits})"
            else:
                print("Invalid choice.")
                return

            print(f"Result: {result}")
            self.add_to_history(expr, result)

        except ValueError:
            print("Invalid input for this function.")
        except OverflowError:
            print("Error: Number too large.")

    # ---------------- Memory Functions ----------------
    def memory_operations(self):
        """M+, M-, MR, MC"""
        print("\n--- Memory Functions ---")
        print(f"Current Memory: {self.memory}")
        print("1. M+ - Add to memory")
        print("2. M- - Subtract from memory")
        print("3. MR - Recall memory")
        print("4. MC - Clear memory")

        choice = input("Pick 1-4: ").strip()

        if choice == "1":
            val = self.get_number("Value to add to memory: ")
            self.memory += val
            self.save_memory()
            print(f"Memory is now {self.memory}")
        elif choice == "2":
            val = self.get_number("Value to subtract from memory: ")
            self.memory -= val
            self.save_memory()
            print(f"Memory is now {self.memory}")
        elif choice == "3":
            print(f"Memory recalled: {self.memory}")
            self.last_result = self.memory
        elif choice == "4":
            self.memory = 0.0
            self.save_memory()
            print("Memory cleared.")
        else:
            print("Invalid choice.")

    # ---------------- History Functions ----------------
    def view_history(self):
        """Show last 20 calculations"""
        if not self.history:
            print("\nNo history yet. Go calculate something!")
            return

        print("\n--- Calculation History ---")
        for i, entry in enumerate(self.history[-20:], 1):
            print(f"{i}. [{entry['timestamp']}] {entry['expression']} = {entry['result']}")
        print("-" * 30)

        choice = input("Enter number to reuse result, or press Enter to go back: ").strip()
        if choice.isdigit():
            idx = int(choice) - 1
            recent = self.history[-20:]
            if 0 <= idx < len(recent):
                self.last_result = recent[idx]['result']
                print(f"Loaded {self.last_result} as last result. Use 'ans' in next calc.")

    def clear_history(self):
        """Delete all history"""
        confirm = input("Delete all history? This cannot be undone. y/n: ").lower()
        if confirm == 'y':
            self.history = []
            if os.path.exists(HISTORY_FILE):
                os.remove(HISTORY_FILE)
            print("History cleared.")
        else:
            print("Cancelled.")

    # ---------------- Expression Mode ----------------
    def expression_mode(self):
        """Let user type full expressions like '2 + 3 * (4 - 1)'"""
        print("\n--- Expression Mode ---")
        print("Type an expression using numbers, +, -, *, /, //, %, **, ()")
        print("You can use 'ans' for last result and 'mem' for memory.")
        print("Example: ans * 2 + mem")
        expr = input("Enter expression: ").strip()

        if not expr:
            return

        # Replace ans and mem for user convenience
        safe_expr = expr.replace("ans", str(self.last_result))
        safe_expr = safe_expr.replace("mem", str(self.memory))

        # Whitelist characters to avoid unsafe eval
        allowed = "0123456789.+-*/%() "
        if any(c not in allowed for c in safe_expr):
            print("Error: Only numbers and + - * / // % ** () allowed.")
            return

        try:
            # Using eval but restricted. For beginners, this is okay.
            # For production, use ast.literal_eval or a proper parser.
            result = eval(safe_expr, {"__builtins__": {}}, {})
            print(f"Result: {result}")
            self.add_to_history(expr, result)
        except ZeroDivisionError:
            print("Error: Cannot divide by zero.")
        except SyntaxError:
            print("Error: Invalid expression syntax.")
        except Exception as e:
            print(f"Error: {e}")

    def use_last_result(self):
        """Quick calc starting with last result"""
        if self.last_result == 0:
            print("No last result yet. Do a calculation first.")
            return

        print(f"\nStarting with last result: {self.last_result}")
        print("Operations: + - * / **")
        op = input("Choose operation: ").strip()
        if op not in ['+', '-', '*', '/', '**']:
            print("Invalid operation.")
            return

        b = self.get_number("Enter second number: ")
        a = self.last_result
        expr = f"{a} {op} {b}"

        try:
            if op == '+':
                result = a + b
            elif op == '-':
                result = a - b
            elif op == '*':
                result = a * b
            elif op == '/':
                result = a / b
            elif op == '**':
                result = a ** b

            print(f"Result: {result}")
            self.add_to_history(expr, result)
        except ZeroDivisionError:
            print("Error: Cannot divide by zero.")

    def run(self):
        """Main program loop"""
        print("Welcome to Python Calculator Deluxe!")
        print("Type 'ans' to use last result, 'mem' to use memory value.")

        while True:
            self.display_menu()
            choice = input("Choose 1-9: ").strip()

            if choice == "1":
                self.basic_math()
            elif choice == "2":
                self.scientific_math()
            elif choice == "3":
                self.utility_math()
            elif choice == "4":
                self.memory_operations()
            elif choice == "5":
                self.use_last_result()
            elif choice == "6":
                self.view_history()
            elif choice == "7":
                self.clear_history()
            elif choice == "8":
                self.expression_mode()
            elif choice == "9":
                print("\nThanks for calculating! Goodbye!")
                break
            else:
                print("Please pick a number from 1 to 9.")

            input("\nPress Enter to continue...")

if __name__ == "__main__":
    calc = Calculator()
    calc.run()