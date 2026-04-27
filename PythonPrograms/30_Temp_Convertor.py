import json
import os
from datetime import datetime

HISTORY_FILE = "temp_history.json"
FAVORITES_FILE = "temp_favorites.json"

class TemperatureConverter:
    """Full featured temperature converter with history and extras"""

    def __init__(self):
        self.history = self.load_history()
        self.favorites = self.load_favorites()
        self.last_result = None
        # All formulas convert to Celsius first, then to target
        self.scales = {
            "C": {"name": "Celsius", "symbol": "°C"},
            "F": {"name": "Fahrenheit", "symbol": "°F"},
            "K": {"name": "Kelvin", "symbol": "K"},
            "R": {"name": "Rankine", "symbol": "°R"},
            "Re": {"name": "Reaumur", "symbol": "°Re"}
        }

    def load_history(self):
        """Load conversion history from file"""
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
            json.dump(self.history[-200:], f, indent=2)

    def load_favorites(self):
        """Load favorite conversions"""
        if os.path.exists(FAVORITES_FILE):
            try:
                with open(FAVORITES_FILE, "r") as f:
                    return json.load(f)
            except json.JSONDecodeError:
                return []
        return []

    def save_favorites(self):
        """Save favorites to JSON"""
        with open(FAVORITES_FILE, "w") as f:
            json.dump(self.favorites, f, indent=2)

    def add_to_history(self, value, from_scale, to_scale, result):
        """Record a conversion"""
        entry = {
            "timestamp": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
            "input": f"{value} {self.scales[from_scale]['symbol']}",
            "output": f"{result:.4f} {self.scales[to_scale]['symbol']}",
            "from": from_scale,
            "to": to_scale,
            "value_in": value,
            "value_out": result
        }
        self.history.append(entry)
        self.save_history()
        self.last_result = result

    def display_menu(self):
        """Main menu"""
        print("\n" + "="*55)
        print(" TEMPERATURE CONVERTER DELUXE")
        print("="*55)
        if self.last_result is not None:
            print(f"Last Result: {self.last_result:.4f}")
        print("-" * 55)
        print("1. Single Conversion")
        print("2. Batch Convert: One value to all scales")
        print("3. Range Convert: Table of values")
        print("4. Compare Two Temperatures")
        print("5. Weather Facts: Get context for your temp")
        print("6. View History")
        print("7. Save Favorite Conversion")
        print("8. View Favorites")
        print("9. Clear History")
        print("10. Quit")
        print("="*55)

    def list_scales(self):
        """Show all available scales"""
        print("\n--- Available Scales ---")
        for key, data in self.scales.items():
            print(f"{key}: {data['name']} {data['symbol']}")
        print("-" * 26)

    def get_scale_choice(self, prompt="Choose scale: "):
        """Get valid scale from user"""
        while True:
            self.list_scales()
            choice = input(prompt).strip().upper()
            if choice in self.scales:
                return choice
            print("Invalid scale. Pick from the list above.")

    def get_temperature(self, prompt="Enter temperature: "):
        """Get valid number, allows 'last' keyword"""
        while True:
            user_input = input(prompt).strip().lower()
            if user_input == "last" and self.last_result is not None:
                return self.last_result
            try:
                return float(user_input)
            except ValueError:
                print("Invalid number. You can also type 'last' to use last result.")

    # ---------------- Core Conversion Logic ----------------
    def to_celsius(self, value, from_scale):
        """Convert any scale to Celsius first"""
        if from_scale == "C":
            return value
        elif from_scale == "F":
            return (value - 32) * 5/9
        elif from_scale == "K":
            return value - 273.15
        elif from_scale == "R":
            return (value - 491.67) * 5/9
        elif from_scale == "Re":
            return value * 5/4
        else:
            raise ValueError("Unknown scale")

    def from_celsius(self, celsius, to_scale):
        """Convert Celsius to target scale"""
        if to_scale == "C":
            return celsius
        elif to_scale == "F":
            return celsius * 9/5 + 32
        elif to_scale == "K":
            return celsius + 273.15
        elif to_scale == "R":
            return (celsius + 273.15) * 9/5
        elif to_scale == "Re":
            return celsius * 4/5
        else:
            raise ValueError("Unknown scale")

    def convert(self, value, from_scale, to_scale):
        """Main conversion using Celsius as intermediate"""
        celsius = self.to_celsius(value, from_scale)
        result = self.from_celsius(celsius, to_scale)
        return result

    def check_absolute_zero(self, value, scale):
        """Warn if below absolute zero"""
        absolute_zeros = {"C": -273.15, "F": -459.67, "K": 0, "R": 0, "Re": -218.52}
        if value < absolute_zeros[scale]:
            return False, f"Below absolute zero! Minimum for {scale} is {absolute_zeros[scale]}"
        return True, ""

    # ---------------- Feature 1: Single Conversion ----------------
    def single_conversion(self):
        """Convert one value from one scale to another"""
        print("\n--- Single Conversion ---")
        from_scale = self.get_scale_choice("Convert FROM which scale: ")
        to_scale = self.get_scale_choice("Convert TO which scale: ")
        value = self.get_temperature(f"Enter temperature in {self.scales[from_scale]['symbol']}: ")

        valid, msg = self.check_absolute_zero(value, from_scale)
        if not valid:
            print(f"Error: {msg}")
            return

        result = self.convert(value, from_scale, to_scale)
        print(f"\nResult: {value} {self.scales[from_scale]['symbol']} = {result:.4f} {self.scales[to_scale]['symbol']}")
        self.add_to_history(value, from_scale, to_scale, result)

    # ---------------- Feature 2: Batch Convert ----------------
    def batch_convert(self):
        """Convert one value to all other scales"""
        print("\n--- Batch Convert: One Value to All Scales ---")
        from_scale = self.get_scale_choice("Pick starting scale: ")
        value = self.get_temperature(f"Enter temperature in {self.scales[from_scale]['symbol']}: ")

        valid, msg = self.check_absolute_zero(value, from_scale)
        if not valid:
            print(f"Error: {msg}")
            return

        print(f"\n{value} {self.scales[from_scale]['symbol']} equals:")
        print("-" * 35)
        for to_scale in self.scales:
            if to_scale == from_scale:
                continue
            result = self.convert(value, from_scale, to_scale)
            print(f"{result:>12.4f} {self.scales[to_scale]['symbol']:<5} ({self.scales[to_scale]['name']})")
            self.add_to_history(value, from_scale, to_scale, result)
        print("-" * 35)

    # ---------------- Feature 3: Range Convert ----------------
    def range_convert(self):
        """Convert a range of values and show table"""
        print("\n--- Range Convert: Make a Table ---")
        from_scale = self.get_scale_choice("Convert FROM which scale: ")
        to_scale = self.get_scale_choice("Convert TO which scale: ")

        start = self.get_temperature("Start value: ")
        end = self.get_temperature("End value: ")
        step = self.get_temperature("Step size: ")

        if step == 0:
            print("Step cannot be zero.")
            return
        if (end - start) / step > 100:
            print("Too many rows. Max 100 steps.")
            return

        print(f"\nConversion Table: {self.scales[from_scale]['name']} to {self.scales[to_scale]['name']}")
        print(f"{self.scales[from_scale]['symbol']:>12} | {self.scales[to_scale]['symbol']:>12}")
        print("-" * 27)

        current = start
        while (step > 0 and current <= end) or (step < 0 and current >= end):
            valid, _ = self.check_absolute_zero(current, from_scale)
            if valid:
                result = self.convert(current, from_scale, to_scale)
                print(f"{current:>12.2f} | {result:>12.2f}")
            else:
                print(f"{current:>12.2f} | {'Below abs zero':>12}")
            current += step
        print("-" * 27)

    # ---------------- Feature 4: Compare ----------------
    def compare_temperatures(self):
        """Compare two temps and tell which is hotter"""
        print("\n--- Compare Two Temperatures ---")
        print("First temperature:")
        scale1 = self.get_scale_choice("Scale 1: ")
        temp1 = self.get_temperature(f"Value 1 in {self.scales['symbol']}: ")

        print("\nSecond temperature:")
        scale2 = self.get_scale_choice("Scale 2: ")
        temp2 = self.get_temperature(f"Value 2 in {self.scales['symbol']}: ")

        # Convert both to Celsius to compare
        c1 = self.to_celsius(temp1, scale1)
        c2 = self.to_celsius(temp2, scale2)

        print(f"\n{temp1} {self.scales['symbol']} vs {temp2} {self.scales['symbol']}")
        print("-" * 40)
        print(f"In Celsius: {c1:.2f}°C vs {c2:.2f}°C")

        diff = abs(c1 - c2)
        if c1 > c2:
            print(f"First is hotter by {diff:.2f}°C")
        elif c2 > c1:
            print(f"Second is hotter by {diff:.2f}°C")
        else:
            print("They are the same temperature!")

    # ---------------- Feature 5: Weather Facts ----------------
    def weather_facts(self):
        """Give context for a temperature"""
        print("\n--- Weather Facts ---")
        scale = self.get_scale_choice("Pick scale: ")
        temp = self.get_temperature(f"Enter temperature in {self.scales[scale]['symbol']}: ")
        celsius = self.to_celsius(temp, scale)

        print(f"\n{temp} {self.scales[scale]['symbol']} = {celsius:.1f}°C")
        print("Context:", end=" ")

        if celsius < -50:
            print("Colder than Antarctica in winter. Instant frostbite.")
        elif celsius < -20:
            print("Freezing. Similar to a Siberian winter.")
        elif celsius < 0:
            print("Below freezing. Water turns to ice.")
        elif celsius < 10:
            print("Cold. You need a jacket.")
        elif celsius < 20:
            print("Cool. Long sleeves weather.")
        elif celsius < 26:
            print("Room temperature. Pretty comfortable.")
        elif celsius < 32:
            print("Warm. Summer day.")
        elif celsius < 40:
            print("Hot. Stay hydrated.")
        elif celsius < 60:
            print("Very hot. Like a sauna.")
        elif celsius < 100:
            print("Extremely hot. Water is close to boiling.")
        elif celsius == 100:
            print("Water boils at sea level.")
        else:
            print("Hotter than boiling water! Like an oven.")

        # Fun comparisons
        if abs(celsius - 37) < 1:
            print("Fun fact: This is human body temperature.")
        if abs(celsius - 21) < 1:
            print("Fun fact: This is typical room temperature.")
        if abs(celsius - 0) < 0.5:
            print("Fun fact: This is the freezing point of water.")

    # ---------------- History and Favorites ----------------
    def view_history(self):
        """Show recent conversions"""
        if not self.history:
            print("\nNo history yet. Do some conversions first!")
            return

        print("\n--- Conversion History: Last 20 ---")
        for i, entry in enumerate(self.history[-20:], 1):
            print(f"{i}. [{entry['timestamp']}] {entry['input']} -> {entry['output']}")
        print("-" * 40)

    def save_favorite(self):
        """Save a common conversion to favorites"""
        if not self.history:
            print("\nNo history to save from. Do a conversion first.")
            return

        print("\n--- Save Favorite ---")
        print("Recent conversions:")
        for i, entry in enumerate(self.history[-5:], 1):
            print(f"{i}. {entry['input']} -> {entry['output']}")

        choice = input("Pick number to save, or press Enter to cancel: ").strip()
        if choice.isdigit():
            idx = int(choice) - 1
            recent = self.history[-5:]
            if 0 <= idx < len(recent):
                fav = recent[idx]
                if fav not in self.favorites:
                    self.favorites.append(fav)
                    self.save_favorites()
                    print("Saved to favorites!")
                else:
                    print("Already in favorites.")
            else:
                print("Invalid number.")

    def view_favorites(self):
        """Show saved favorites"""
        if not self.favorites:
            print("\nNo favorites yet. Save some from history.")
            return

        print("\n--- Favorite Conversions ---")
        for i, entry in enumerate(self.favorites, 1):
            print(f"{i}. {entry['input']} -> {entry['output']}")
        print("-" * 30)

        choice = input("Enter number to reuse, or press Enter to go back: ").strip()
        if choice.isdigit():
            idx = int(choice) - 1
            if 0 <= idx < len(self.favorites):
                result = self.favorites[idx]['value_out']
                print(f"\nReusing result: {result}")
                self.last_result = result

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
        print("Welcome to Temperature Converter Deluxe!")
        print("Supports Celsius, Fahrenheit, Kelvin, Rankine, Reaumur.")
        print("Type 'last' when entering temps to reuse last result.")

        while True:
            self.display_menu()
            choice = input("Choose 1-10: ").strip()

            if choice == "1":
                self.single_conversion()
            elif choice == "2":
                self.batch_convert()
            elif choice == "3":
                self.range_convert()
            elif choice == "4":
                self.compare_temperatures()
            elif choice == "5":
                self.weather_facts()
            elif choice == "6":
                self.view_history()
            elif choice == "7":
                self.save_favorite()
            elif choice == "8":
                self.view_favorites()
            elif choice == "9":
                self.clear_history()
            elif choice == "10":
                print("\nStay warm or cool! Goodbye!")
                break
            else:
                print("Please pick 1-10.")

            input("\nPress Enter to continue...")

if __name__ == "__main__":
    converter = TemperatureConverter()
    converter.run()