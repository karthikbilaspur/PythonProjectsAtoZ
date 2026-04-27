import json
import os
from datetime import datetime
from decimal import Decimal, ROUND_HALF_UP, ROUND_UP, ROUND_DOWN

HISTORY_FILE = "tip_history.json"
PRESETS_FILE = "tip_presets.json"

class TipCalculator:
    """Full featured tip calculator with splitting, tax, and history"""

    def __init__(self):
        self.history = self.load_history()
        self.presets = self.load_presets()
        self.last_calc = None

    def load_history(self):
        """Load past calculations from file"""
        if os.path.exists(HISTORY_FILE):
            try:
                with open(HISTORY_FILE, "r") as f:
                    return json.load(f)
            except json.JSONDecodeError:
                return []
        return []

    def save_history(self):
        """Save history to JSON"""
        with open(HISTORY_FILE, "w") as f:
            json.dump(self.history[-100:], f, indent=2)

    def load_presets(self):
        """Load custom tip percentages"""
        default_presets = {
            "US Standard": 15,
            "Good Service": 18,
            "Great Service": 20,
            "Excellent": 22,
            "Pick-up Order": 10
        }
        if os.path.exists(PRESETS_FILE):
            try:
                with open(PRESETS_FILE, "r") as f:
                    loaded = json.load(f)
                    default_presets.update(loaded)
                    return default_presets
            except json.JSONDecodeError:
                return default_presets
        return default_presets

    def save_presets(self):
        """Save custom presets"""
        with open(PRESETS_FILE, "w") as f:
            json.dump(self.presets, f, indent=2)

    def add_to_history(self, data):
        """Record a calculation with timestamp"""
        entry = {
            "timestamp": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
            **data
        }
        self.history.append(entry)
        self.save_history()
        self.last_calc = data

    def display_menu(self):
        """Main menu"""
        print("\n" + "="*55)
        print(" TIP CALCULATOR DELUXE")
        print("="*55)
        if self.last_calc:
            print(f"Last Total: ${self.last_calc['total']:.2f} | Per Person: ${self.last_calc['per_person']:.2f}")
        print("-" * 55)
        print("1. Quick Tip: Bill + Tip % + Split")
        print("2. Detailed Mode: Bill + Tax + Tip + Split")
        print("3. Fair Split: Round so everyone pays whole dollars")
        print("4. Reverse Tip: What was the original bill?")
        print("5. Tip Comparison: Compare different tip %")
        print("6. Custom Tip Presets")
        print("7. View History")
        print("8. Clear History")
        print("9. Quit")
        print("="*55)

    def get_money(self, prompt="Enter amount: $"):
        """Safely get monetary amount, allows 'last' keyword"""
        while True:
            user_input = input(prompt).strip().lower()
            if user_input == "last" and self.last_calc:
                return Decimal(str(self.last_calc['bill']))
            try:
                val = Decimal(user_input)
                if val < 0:
                    print("Amount cannot be negative.")
                    continue
                return val
            except:
                print("Invalid amount. Enter numbers only, like 45.50")

    def get_int(self, prompt="Enter number: "):
        """Safely get integer for people count"""
        while True:
            user_input = input(prompt).strip()
            try:
                val = int(user_input)
                if val < 1:
                    print("Must be at least 1.")
                    continue
                return val
            except ValueError:
                print("Enter a whole number.")

    def get_tip_percent(self):
        """Choose tip from presets or custom"""
        print("\n--- Select Tip Percentage ---")
        preset_list = list(self.presets.items())
        for i, (name, percent) in enumerate(preset_list, 1):
            print(f"{i}. {name}: {percent}%")
        print(f"{len(preset_list) + 1}. Custom percentage")

        choice = input(f"Pick 1-{len(preset_list) + 1}: ").strip()
        if choice.isdigit():
            idx = int(choice) - 1
            if 0 <= idx < len(preset_list):
                return Decimal(str(preset_list[idx][1]))
            elif idx == len(preset_list):
                while True:
                    custom = input("Enter custom tip %: ").strip()
                    try:
                        val = Decimal(custom)
                        if val < 0:
                            print("Tip cannot be negative.")
                            continue
                        return val
                    except:
                        print("Invalid percentage.")
        print("Invalid choice. Using 15% default.")
        return Decimal("15")

    def round_money(self, amount, mode="half_up"):
        """Round to cents using Decimal"""
        if mode == "up":
            return amount.quantize(Decimal("0.01"), rounding=ROUND_UP)
        elif mode == "down":
            return amount.quantize(Decimal("0.01"), rounding=ROUND_DOWN)
        else:
            return amount.quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)

    def format_money(self, amount):
        """Format Decimal as $X.XX"""
        return f"${amount:.2f}"

    # ---------------- Feature 1: Quick Tip ----------------
    def quick_tip(self):
        """Simple bill + tip + split"""
        print("\n--- Quick Tip Calculator ---")
        bill = self.get_money("Bill amount: $")
        tip_percent = self.get_tip_percent()
        people = self.get_int("Split between how many people: ")

        tip_amount = bill * (tip_percent / Decimal(100))
        total = bill + tip_amount
        per_person = total / Decimal(people)

        tip_amount = self.round_money(tip_amount)
        total = self.round_money(total)
        per_person = self.round_money(per_person)

        print("\n" + "-" * 40)
        print(f"Bill: {self.format_money(bill)}")
        print(f"Tip {tip_percent}%: {self.format_money(tip_amount)}")
        print(f"Total: {self.format_money(total)}")
        print(f"Per Person: {self.format_money(per_person)} ({people} people)")
        print("-" * 40)

        self.add_to_history({
            "mode": "Quick",
            "bill": float(bill),
            "tip_percent": float(tip_percent),
            "tip_amount": float(tip_amount),
            "total": float(total),
            "people": people,
            "per_person": float(per_person)
        })

    # ---------------- Feature 2: Detailed Mode ----------------
    def detailed_mode(self):
        """Bill + Tax + Tip on pre-tax or post-tax + Split"""
        print("\n--- Detailed Mode: Bill + Tax + Tip ---")
        bill = self.get_money("Pre-tax bill amount: $")

        tax_choice = input("Add tax? y/n: ").lower()
        if tax_choice == 'y':
            tax_percent = self.get_money("Tax %: ")
            tax_amount = bill * (tax_percent / Decimal(100))
        else:
            tax_percent = Decimal(0)
            tax_amount = Decimal(0)

        subtotal = bill + tax_amount

        tip_base = input("Tip on pre-tax or post-tax amount? pre/post: ").lower()
        if tip_base == "post":
            tip_base_amount = subtotal
            base_note = "post-tax"
        else:
            tip_base_amount = bill
            base_note = "pre-tax"

        tip_percent = self.get_tip_percent()
        tip_amount = tip_base_amount * (tip_percent / Decimal(100))
        total = subtotal + tip_amount

        people = self.get_int("Split between how many people: ")
        per_person = total / Decimal(people)

        # Round everything
        tax_amount = self.round_money(tax_amount)
        tip_amount = self.round_money(tip_amount)
        total = self.round_money(total)
        per_person = self.round_money(per_person)

        print("\n" + "-" * 45)
        print(f"Bill: {self.format_money(bill)}")
        if tax_percent > 0:
            print(f"Tax {tax_percent}%: {self.format_money(tax_amount)}")
            print(f"Subtotal: {self.format_money(subtotal)}")
        print(f"Tip {tip_percent}% on {base_note}: {self.format_money(tip_amount)}")
        print(f"Total: {self.format_money(total)}")
        print(f"Per Person: {self.format_money(per_person)} ({people} people)")
        print("-" * 45)

        self.add_to_history({
            "mode": "Detailed",
            "bill": float(bill),
            "tax_percent": float(tax_percent),
            "tax_amount": float(tax_amount),
            "tip_percent": float(tip_percent),
            "tip_base": base_note,
            "tip_amount": float(tip_amount),
            "total": float(total),
            "people": people,
            "per_person": float(per_person)
        })

    # ---------------- Feature 3: Fair Split ----------------
    def fair_split(self):
        """Round so each person pays whole dollars, adjust tip to match"""
        print("\n--- Fair Split: Everyone Pays Whole Dollars ---")
        bill = self.get_money("Bill amount: $")
        tip_percent = self.get_tip_percent()
        people = self.get_int("Split between how many people: ")

        tip_amount = bill * (tip_percent / Decimal(100))
        total = bill + tip_amount
        per_person_exact = total / Decimal(people)

        # Round per person up to next dollar
        per_person_rounded = self.round_money(per_person_exact, mode="up").quantize(Decimal("1"), rounding=ROUND_UP)
        new_total = per_person_rounded * Decimal(people)
        new_tip = new_total - bill
        new_tip_percent = (new_tip / bill) * Decimal(100) if bill > 0 else Decimal(0)

        print("\n" + "-" * 50)
        print("Original Calculation:")
        print(f" Tip {tip_percent}%: {self.format_money(tip_amount)} | Per Person: {self.format_money(per_person_exact)}")
        print("\nAdjusted for Fair Split:")
        print(f" Per Person: {self.format_money(per_person_rounded)} (rounded up)")
        print(f" New Total: {self.format_money(new_total)}")
        print(f" New Tip: {self.format_money(new_tip)} which is {new_tip_percent:.2f}%")
        print("-" * 50)

        self.add_to_history({
            "mode": "Fair Split",
            "bill": float(bill),
            "original_tip_percent": float(tip_percent),
            "adjusted_tip_percent": float(new_tip_percent),
            "total": float(new_total),
            "people": people,
            "per_person": float(per_person_rounded)
        })

    # ---------------- Feature 4: Reverse Tip ----------------
    def reverse_tip(self):
        """Given total and tip %, find original bill"""
        print("\n--- Reverse Tip: Find Original Bill ---")
        total = self.get_money("Total paid including tip: $")
        tip_percent = self.get_money("Tip percentage that was used: ")

        # total = bill * (1 + tip_percent/100)
        # bill = total / (1 + tip_percent/100)
        divisor = Decimal(1) + (tip_percent / Decimal(100))
        bill = total / divisor
        tip_amount = total - bill

        bill = self.round_money(bill)
        tip_amount = self.round_money(tip_amount)

        print("\n" + "-" * 40)
        print(f"Total Paid: {self.format_money(total)}")
        print(f"Tip {tip_percent}%: {self.format_money(tip_amount)}")
        print(f"Original Bill: {self.format_money(bill)}")
        print("-" * 40)

        self.add_to_history({
            "mode": "Reverse",
            "total": float(total),
            "tip_percent": float(tip_percent),
            "tip_amount": float(tip_amount),
            "bill": float(bill)
        })

    # ---------------- Feature 5: Tip Comparison ----------------
    def tip_comparison(self):
        """Show what total looks like at different tip rates"""
        print("\n--- Tip Comparison ---")
        bill = self.get_money("Bill amount: $")
        people = self.get_int("Split between how many people: ")

        percentages = [10, 15, 18, 20, 22, 25]
        print(f"\nComparing tip rates for {self.format_money(bill)} split {people} ways:")
        print(f"{'Tip %':>6} | {'Tip Amt':>10} | {'Total':>10} | {'Per Person':>12}")
        print("-" * 50)

        for p in percentages:
            tip_amt = bill * (Decimal(p) / Decimal(100))
            total = bill + tip_amt
            per_person = total / Decimal(people)
            print(f"{p:>5}% | {self.format_money(tip_amt):>10} | {self.format_money(total):>10} | {self.format_money(per_person):>12}")

        print("-" * 50)

    # ---------------- Feature 6: Custom Presets ----------------
    def manage_presets(self):
        """Add or view custom tip presets"""
        print("\n--- Custom Tip Presets ---")
        print("1. View presets")
        print("2. Add new preset")
        print("3. Delete preset")
        choice = input("Pick 1-3: ").strip()

        if choice == "1":
            print("\nCurrent Presets:")
            for name, percent in self.presets.items():
                print(f" {name}: {percent}%")
        elif choice == "2":
            name = input("Preset name: ").strip()
            if not name:
                print("Name cannot be empty.")
                return
            percent = self.get_money("Tip percentage: ")
            self.presets[name] = float(percent)
            self.save_presets()
            print(f"Saved {name}: {percent}%")
        elif choice == "3":
            preset_list = list(self.presets.keys())
            for i, name in enumerate(preset_list, 1):
                print(f"{i}. {name}: {self.presets[name]}%")
            idx = input("Enter number to delete: ").strip()
            if idx.isdigit():
                i = int(idx) - 1
                if 0 <= i < len(preset_list):
                    del self.presets[preset_list[i]]
                    self.save_presets()
                    print("Deleted.")
                else:
                    print("Invalid number.")
        else:
            print("Invalid choice.")

    # ---------------- History ----------------
    def view_history(self):
        """Show recent calculations"""
        if not self.history:
            print("\nNo history yet. Calculate something first!")
            return

        print("\n--- History: Last 15 ---")
        for i, entry in enumerate(self.history[-15:], 1):
            mode = entry.get("mode", "Unknown")
            total = entry.get("total", 0)
            per_person = entry.get("per_person", "N/A")
            print(f"{i}. [{entry['timestamp']}] {mode} | Total: ${total:.2f} | Per Person: ${per_person}")
        print("-" * 40)

    def clear_history(self):
        """Delete all history"""
        confirm = input("Delete all history? y/n: ").lower()
        if confirm == 'y':
            self.history = []
            if os.path.exists(HISTORY_FILE):
                os.remove(HISTORY_FILE)
            print("History cleared.")
        else:
            print("Cancelled.")

    def run(self):
        """Main program loop"""
        print("Welcome to Tip Calculator Deluxe!")
        print("Handles tax, custom tips, fair splits, and more.")
        print("Type 'last' when entering bill to reuse last total.")

        while True:
            self.display_menu()
            choice = input("Choose 1-9: ").strip()

            if choice == "1":
                self.quick_tip()
            elif choice == "2":
                self.detailed_mode()
            elif choice == "3":
                self.fair_split()
            elif choice == "4":
                self.reverse_tip()
            elif choice == "5":
                self.tip_comparison()
            elif choice == "6":
                self.manage_presets()
            elif choice == "7":
                self.view_history()
            elif choice == "8":
                self.clear_history()
            elif choice == "9":
                print("\nThanks for using Tip Calculator! Tip your server!")
                break
            else:
                print("Please pick 1-9.")

            input("\nPress Enter to continue...")

if __name__ == "__main__":
    calc = TipCalculator()
    calc.run()