import json
import os
from datetime import datetime
from calendar import monthrange, isleap, leapdays

HISTORY_FILE = "leap_history.json"

class LeapYearChecker:
    """Full featured leap year checker with extras"""

    def __init__(self):
        self.history = self.load_history()
        self.last_check = None

    def load_history(self):
        """Load past checks from file"""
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
            json.dump(self.history[-300:], f, indent=2)

    def add_to_history(self, data):
        """Record a check with timestamp"""
        entry = {
            "timestamp": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
            **data
        }
        self.history.append(entry)
        self.save_history()
        self.last_check = data

    def display_menu(self):
        """Main menu"""
        print("\n" + "="*55)
        print(" LEAP YEAR CHECKER DELUXE")
        print("="*55)
        if self.last_check:
            year = self.last_check.get('year', 'N/A')
            result = self.last_check.get('result', 'N/A')
            print(f"Last Check: {year} is {result}")
        print("-" * 55)
        print("1. Check Single Year")
        print("2. Check Range of Years")
        print("3. Check List of Years")
        print("4. Next Leap Year After a Year")
        print("5. Previous Leap Year Before a Year")
        print("6. Count Leap Years in Range")
        print("7. Explain Leap Year Rules")
        print("8. February Calendar View")
        print("9. Leap Day Birthday Facts")
        print("10. Find Leap Years by Century")
        print("11. View History")
        print("12. Clear History")
        print("13. Quit")
        print("="*55)

    def get_year(self, prompt="Enter year: "):
        """Safely get year from user, allows 'last' keyword"""
        while True:
            user_input = input(prompt).strip().lower()
            if user_input == "last" and self.last_check:
                return self.last_check['year']
            if user_input == "current":
                return datetime.now().year
            try:
                year = int(user_input)
                if year < 1:
                    print("Year must be positive. Gregorian calendar starts at 1 AD.")
                    continue
                if year > 9999:
                    print("Let's keep it under year 9999 for sanity.")
                    continue
                return year
            except ValueError:
                print("Invalid year. Enter a number, 'current', or 'last'.")

    # ---------------- Core Leap Year Logic ----------------
    def is_leap_year_manual(self, year):
        """Manual implementation of leap year rules for teaching"""
        # Rule 1: Divisible by 4
        # Rule 2: If divisible by 100, must also be divisible by 400
        if year % 4 == 0:
            if year % 100 == 0:
                if year % 400 == 0:
                    return True, "Divisible by 400"
                else:
                    return False, "Divisible by 100 but not 400"
            else:
                return True, "Divisible by 4 and not by 100"
        else:
            return False, "Not divisible by 4"

    def is_leap_year(self, year):
        """Wrapper using calendar.isleap but we use manual for explanation"""
        return isleap(year)

    # ---------------- Feature 1: Single Year Check ----------------
    def check_single_year(self):
        """Check if one year is leap and explain why"""
        print("\n--- Check Single Year ---")
        year = self.get_year()
        is_leap, reason = self.is_leap_year_manual(year)
        result_str = "a LEAP YEAR" if is_leap else "NOT a leap year"

        print("\n" + "-" * 50)
        print(f"Year: {year}")
        print(f"Result: {year} is {result_str}")
        print(f"Reason: {reason}")
        print(f"February had {29 if is_leap else 28} days")
        print(f"Year had {366 if is_leap else 365} days total")
        print("-" * 50)

        self.add_to_history({
            "mode": "Single",
            "year": year,
            "result": result_str,
            "reason": reason,
            "feb_days": 29 if is_leap else 28
        })

    # ---------------- Feature 2: Range Check ----------------
    def check_range(self):
        """Check all years in a range"""
        print("\n--- Check Range of Years ---")
        start = self.get_year("Start year: ")
        end = self.get_year("End year: ")

        if start > end:
            start, end = end, start

        if end - start > 500:
            confirm = input(f"That's {end-start+1} years. Continue? y/n: ").lower()
            if confirm != 'y':
                return

        leap_years = []
        non_leap = []

        for y in range(start, end + 1):
            if self.is_leap_year(y):
                leap_years.append(y)
            else:
                non_leap.append(y)

        print(f"\n--- Leap Years from {start} to {end} ---")
        print(f"Found {len(leap_years)} leap years:")
        # Print in columns of 10
        for i in range(0, len(leap_years), 10):
            print(" ".join(map(str, leap_years[i:i+10])))

        print(f"\nTotal: {len(leap_years)} leap, {len(non_leap)} non-leap")
        print(f"Using calendar.leapdays: {leapdays(start, end+1)} leap days in range")

        self.add_to_history({
            "mode": "Range",
            "start": start,
            "end": end,
            "leap_count": len(leap_years),
            "total_count": end - start + 1
        })

    # ---------------- Feature 3: List Check ----------------
    def check_list(self):
        """Check comma separated list of years"""
        print("\n--- Check List of Years ---")
        print("Enter years separated by commas or spaces")
        print("Example: 2000, 2004, 1900, 2024")
        user_input = input("Years: ").strip()

        # Parse numbers from input
        import re
        years = [int(y) for y in re.findall(r'\d+', user_input)]

        if not years:
            print("No valid years found.")
            return

        print(f"\n--- Checking {len(years)} Years ---")
        print(f"{'Year':>6} | {'Leap?':>6} | {'Feb Days':>8} | Reason")
        print("-" * 55)

        for year in years:
            is_leap, reason = self.is_leap_year_manual(year)
            leap_str = "Yes" if is_leap else "No"
            feb_days = 29 if is_leap else 28
            print(f"{year:>6} | {leap_str:>6} | {feb_days:>8} | {reason}")

        print("-" * 55)

    # ---------------- Feature 4 & 5: Next/Previous ----------------
    def find_next_leap(self):
        """Find next leap year after given year"""
        print("\n--- Next Leap Year ---")
        year = self.get_year("Enter year: ")
        check_year = year + 1
        count = 0

        while not self.is_leap_year(check_year):
            check_year += 1
            count += 1
            if count > 8: # safety break, max gap is 8 years
                break

        years_until = check_year - year
        print("\n" + "-" * 40)
        print(f"After {year}, next leap year is: {check_year}")
        print(f"That's {years_until} year{'s' if years_until > 1 else ''} later")
        print("-" * 40)

        self.add_to_history({
            "mode": "Next Leap",
            "from_year": year,
            "next_leap": check_year,
            "years_until": years_until
        })

    def find_previous_leap(self):
        """Find previous leap year before given year"""
        print("\n--- Previous Leap Year ---")
        year = self.get_year("Enter year: ")
        check_year = year - 1
        count = 0

        while not self.is_leap_year(check_year) and check_year > 0:
            check_year -= 1
            count += 1
            if count > 8:
                break

        if check_year <= 0:
            print("No previous leap year found before year 1.")
            return

        years_ago = year - check_year
        print("\n" + "-" * 40)
        print(f"Before {year}, previous leap year was: {check_year}")
        print(f"That was {years_ago} year{'s' if years_ago > 1 else ''} ago")
        print("-" * 40)

    # ---------------- Feature 6: Count in Range ----------------
    def count_in_range(self):
        """Count leap years between two years using leapdays"""
        print("\n--- Count Leap Years in Range ---")
        start = self.get_year("Start year: ")
        end = self.get_year("End year: ")

        if start > end:
            start, end = end, start

        # leapdays counts leap years from start up to but not including end
        count = leapdays(start, end + 1)
        total_years = end - start + 1
        percent = (count / total_years) * 100 if total_years > 0 else 0

        print("\n" + "-" * 45)
        print(f"Range: {start} to {end} inclusive")
        print(f"Total Years: {total_years}")
        print(f"Leap Years: {count}")
        print(f"Percentage: {percent:.2f}%")
        print("-" * 45)

    # ---------------- Feature 7: Explain Rules ----------------
    def explain_rules(self):
        """Teach the leap year rules"""
        print("\n--- Leap Year Rules ---")
        print("The Gregorian calendar rules are:")
        print("1. A year is a leap year if divisible by 4")
        print("2. EXCEPT if divisible by 100, then NOT a leap year")
        print("3. EXCEPT if divisible by 400, then IS a leap year")
        print("\nExamples:")
        
        examples = [2000, 1900, 2004, 2024, 2100, 2400]
        for year in examples:
            is_leap, reason = self.is_leap_year_manual(year)
            result = "LEAP" if is_leap else "Not leap"
            print(f"{year}: {result} - {reason}")

        print("\nWhy? To keep calendar aligned with Earth's orbit.")
        print("Earth takes ~365.2422 days to orbit Sun.")
        print("Without leap years, we'd be off by 1 day every 4 years.")
        print("With simple 'every 4 years', we'd be off by 3 days every 400 years.")
        print("The 100/400 rule fixes that to only 1 day off every 3,333 years.")

    # ---------------- Feature 8: February Calendar ----------------
    def february_calendar(self):
        """Show February calendar for a year"""
        print("\n--- February Calendar View ---")
        year = self.get_year("Enter year: ")
        is_leap = self.is_leap_year(year)
        days = 29 if is_leap else 28

        # Get day of week for Feb 1
        feb1 = date(year, 2, 1)
        start_weekday = feb1.weekday() # Monday=0, Sunday=6

        print(f"\nFebruary {year} - {'Leap Year' if is_leap else 'Not Leap'}")
        print("Mo Tu We Th Fr Sa Su")
        print("-" * 20)

        # Print leading spaces
        print("   " * start_weekday, end="")

        for day in range(1, days + 1):
            print(f"{day:2} ", end="")
            if (start_weekday + day) % 7 == 0:
                print() # New line after Sunday
        print("\n" + "-" * 20)

    # ---------------- Feature 9: Leap Day Facts ----------------
    def leap_day_facts(self):
        """Facts about Feb 29 birthdays"""
        print("\n--- Leap Day Birthday Facts ---")
        print("People born on February 29 are called 'leaplings' or 'leapers'")
        print("They celebrate birthdays Feb 28 or Mar 1 in non-leap years")
        print("\nFamous leaplings:")
        print("- Ja Rule, rapper - 1976")
        print("- Tony Robbins, author - 1960") 
        print("- Superman - comics say Feb 29")

        year = self.get_year("Enter a leap year to check: ")
        if not self.is_leap_year(year):
            print(f"\n{year} is NOT a leap year. No Feb 29 that year.")
            next_leap = year + 1
            while not self.is_leap_year(next_leap):
                next_leap += 1
            print(f"Next Feb 29 would be in {next_leap}")
        else:
            print(f"\n{year} IS a leap year. Feb 29 exists!")
            feb29 = date(year, 2, 29)
            print(f"February 29, {year} was a {feb29.strftime('%A')}")

        # Calculate how many Feb 29s since year 1
        total_leap_days = leapdays(1, datetime.now().year + 1)
        print(f"\nThere have been {total_leap_days:,} February 29s since year 1 AD")

    # ---------------- Feature 10: By Century ----------------
    def by_century(self):
        """Find leap years in a century"""
        print("\n--- Leap Years by Century ---")
        century = self.get_int("Enter century like 20 for 1900s: ")
        start_year = (century - 1) * 100 + 1
        end_year = century * 100

        print(f"\nCentury {century}: Years {start_year}-{end_year}")
        leap_list = []
        for y in range(start_year, end_year + 1):
            if self.is_leap_year(y):
                leap_list.append(y)

        print(f"Total leap years: {len(leap_list)}")
        print("They are:")
        for i in range(0, len(leap_list), 8):
            print(" ".join(map(str, leap_list[i:i+8])))

        # Note about century rule
        if end_year % 400 == 0:
            print(f"\nNote: {end_year} IS a leap year because divisible by 400")
        else:
            print(f"\nNote: {end_year} is NOT a leap year because divisible by 100 but not 400")

    # ---------------- History ----------------
    def view_history(self):
        """Show recent checks"""
        if not self.history:
            print("\nNo history yet. Check some years first!")
            return

        print("\n--- History: Last 20 ---")
        for i, entry in enumerate(self.history[-20:], 1):
            mode = entry.get('mode', 'Unknown')
            if mode == "Single":
                print(f"{i}. [{entry['timestamp']}] Year {entry['year']}: {entry['result']}")
            elif mode == "Range":
                print(f"{i}. [{entry['timestamp']}] Range {entry['start']}-{entry['end']}: {entry['leap_count']} leap years")
            else:
                print(f"{i}. [{entry['timestamp']}] {mode}")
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
        print("Welcome to Leap Year Checker Deluxe!")
        print("Check any year, range, or learn the rules.")
        print("Type 'current' for current year, 'last' for last check.")

        while True:
            self.display_menu()
            choice = input("Choose 1-13: ").strip()

            if choice == "1":
                self.check_single_year()
            elif choice == "2":
                self.check_range()
            elif choice == "3":
                self.check_list()
            elif choice == "4":
                self.find_next_leap()
            elif choice == "5":
                self.find_previous_leap()
            elif choice == "6":
                self.count_in_range()
            elif choice == "7":
                self.explain_rules()
            elif choice == "8":
                self.february_calendar()
            elif choice == "9":
                self.leap_day_facts()
            elif choice == "10":
                self.by_century()
            elif choice == "11":
                self.view_history()
            elif choice == "12":
                self.clear_history()
            elif choice == "13":
                print("\nRemember: 2000 was leap, 1900 was not! Goodbye!")
                break
            else:
                print("Please pick 1-13.")

            input("\nPress Enter to continue...")

if __name__ == "__main__":
    checker = LeapYearChecker()
    checker.run()