import json
import os
from datetime import datetime, date, timedelta
from calendar import monthrange
import math

HISTORY_FILE = "age_history.json"
MILESTONES_FILE = "age_milestones.json"

class AgeCalculator:
    """Full featured age calculator with extras"""

    def __init__(self):
        self.history = self.load_history()
        self.milestones = self.load_milestones()
        self.last_calc = None

        # Zodiac date ranges
        self.zodiac_signs = [
            ("Capricorn", (12, 22), (1, 19)),
            ("Aquarius", (1, 20), (2, 18)),
            ("Pisces", (2, 19), (3, 20)),
            ("Aries", (3, 21), (4, 19)),
            ("Taurus", (4, 20), (5, 20)),
            ("Gemini", (5, 21), (6, 20)),
            ("Cancer", (6, 21), (7, 22)),
            ("Leo", (7, 23), (8, 22)),
            ("Virgo", (8, 23), (9, 22)),
            ("Libra", (9, 23), (10, 22)),
            ("Scorpio", (10, 23), (11, 21)),
            ("Sagittarius", (11, 22), (12, 21))
        ]

        # Planet orbital periods in Earth days
        self.planets = {
            "Mercury": 87.97,
            "Venus": 224.7,
            "Mars": 686.98,
            "Jupiter": 4332.59,
            "Saturn": 10759.22,
            "Uranus": 30688.5,
            "Neptune": 60195.0
        }

    def load_history(self):
        """Load past calculations"""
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

    def load_milestones(self):
        """Load custom milestones like 'turn 25' or '10000 days old'"""
        default_milestones = {
            "10000_days": {"name": "10,000 Days Old", "type": "days", "value": 10000},
            "1_billion_seconds": {"name": "1 Billion Seconds", "type": "seconds", "value": 1000000000},
            "25_years": {"name": "Quarter Century", "type": "years", "value": 25},
            "50_years": {"name": "Half Century", "type": "years", "value": 50}
        }
        if os.path.exists(MILESTONES_FILE):
            try:
                with open(MILESTONES_FILE, "r") as f:
                    loaded = json.load(f)
                    default_milestones.update(loaded)
                    return default_milestones
            except json.JSONDecodeError:
                return default_milestones
        return default_milestones

    def save_milestones(self):
        """Save milestones"""
        with open(MILESTONES_FILE, "w") as f:
            json.dump(self.milestones, f, indent=2)

    def add_to_history(self, data):
        """Record calculation with timestamp"""
        entry = {
            "timestamp": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
            **data
        }
        self.history.append(entry)
        self.save_history()
        self.last_calc = data

    def display_menu(self):
        """Main menu"""
        print("\n" + "="*60)
        print(" AGE CALCULATOR DELUXE")
        print("="*60)
        if self.last_calc:
            name = self.last_calc.get('name', 'Unknown')
            age_str = self.last_calc.get('age_string', 'N/A')
            print(f"Last: {name} is {age_str}")
        print("-" * 60)
        print("1. Calculate Exact Age: Years, Months, Days")
        print("2. Live Age: With Hours, Minutes, Seconds")
        print("3. Next Birthday Countdown")
        print("4. Day of Week Born + Zodiac Sign")
        print("5. Age on Other Planets")
        print("6. Milestone Tracker: 10,000 days, 1 billion seconds")
        print("7. Compare Two Ages")
        print("8. Age Difference: Between two dates")
        print("9. View History")
        print("10. Add Custom Milestone")
        print("11. Clear History")
        print("12. Quit")
        print("="*60)

    def get_date_input(self, prompt="Enter birthdate"):
        """Get valid date from user. Supports YYYY-MM-DD, MM/DD/YYYY, or 'today'"""
        while True:
            user_input = input(f"{prompt} (YYYY-MM-DD or MM/DD/YYYY): ").strip().lower()
            if user_input == "today":
                return date.today()
            if user_input == "last" and self.last_calc:
                try:
                    return datetime.strptime(self.last_calc['birthdate'], "%Y-%m-%d").date()
                except:
                    pass

            # Try YYYY-MM-DD
            try:
                return datetime.strptime(user_input, "%Y-%m-%d").date()
            except ValueError:
                pass

            # Try MM/DD/YYYY
            try:
                return datetime.strptime(user_input, "%m/%d/%Y").date()
            except ValueError:
                pass

            print("Invalid date format. Use YYYY-MM-DD or MM/DD/YYYY, or 'today'")

    def get_name(self):
        """Optional name for the calculation"""
        name = input("Enter name (optional, press Enter to skip): ").strip()
        return name if name else "Anonymous"

    # ---------------- Core Age Calculation ----------------
    def calculate_age_precise(self, birthdate, end_date=None):
        """Calculate exact years, months, days between dates"""
        if end_date is None:
            end_date = date.today()

        if birthdate > end_date:
            raise ValueError("Birthdate cannot be in the future")

        # Calculate years
        years = end_date.year - birthdate.year
        # Adjust if birthday hasn't happened yet this year
        if (end_date.month, end_date.day) < (birthdate.month, birthdate.day):
            years -= 1

        # Calculate months and days
        # Find the anniversary of birthday this year or last year
        if (end_date.month, end_date.day) >= (birthdate.month, birthdate.day):
            last_birthday = date(end_date.year, birthdate.month, birthdate.day)
        else:
            last_birthday = date(end_date.year - 1, birthdate.month, birthdate.day)

        # Months difference
        months = end_date.month - last_birthday.month
        if end_date.day < last_birthday.day:
            months -= 1
        if months < 0:
            months += 12

        # Days difference
        if end_date.day >= last_birthday.day:
            days = end_date.day - last_birthday.day
        else:
            # Days in previous month
            prev_month = end_date.month - 1 if end_date.month > 1 else 12
            prev_year = end_date.year if end_date.month > 1 else end_date.year - 1
            days_in_prev = monthrange(prev_year, prev_month)[1]
            days = days_in_prev - last_birthday.day + end_date.day

        total_days = (end_date - birthdate).days
        return years, months, days, total_days

    def get_zodiac(self, birthdate):
        """Get zodiac sign from birthdate"""
        month, day = birthdate.month, birthdate.day
        for sign, start, end in self.zodiac_signs:
            start_m, start_d = start
            end_m, end_d = end
            if start_m == end_m:
                if month == start_m and start_d <= day <= end_d:
                    return sign
            else:
                if (month == start_m and day >= start_d) or (month == end_m and day <= end_d):
                    return sign
        return "Capricorn" # fallback for Dec 22-31

    def get_day_of_week(self, birthdate):
        """Return day name"""
        return birthdate.strftime("%A")

    # ---------------- Feature 1: Exact Age ----------------
    def calculate_exact_age(self):
        """Basic age in Y/M/D"""
        print("\n--- Calculate Exact Age ---")
        name = self.get_name()
        birthdate = self.get_date_input("Birthdate")

        try:
            years, months, days, total_days = self.calculate_age_precise(birthdate)
            age_string = f"{years} years, {months} months, {days} days"

            print("\n" + "-" * 50)
            print(f"Name: {name}")
            print(f"Born: {birthdate.strftime('%B %d, %Y')} ({self.get_day_of_week(birthdate)})")
            print(f"Age: {age_string}")
            print(f"Total days alive: {total_days:,}")
            print(f"Zodiac: {self.get_zodiac(birthdate)}")
            print("-" * 50)

            self.add_to_history({
                "name": name,
                "birthdate": birthdate.isoformat(),
                "age_years": years,
                "age_months": months,
                "age_days": days,
                "total_days": total_days,
                "age_string": age_string,
                "zodiac": self.get_zodiac(birthdate)
            })

        except ValueError as e:
            print(f"Error: {e}")

    # ---------------- Feature 2: Live Age ----------------
    def live_age(self):
        """Age with hours, minutes, seconds from birth time"""
        print("\n--- Live Age Calculator ---")
        print("For accuracy, enter birth time if known")
        name = self.get_name()
        birthdate = self.get_date_input("Birthdate")

        use_time = input("Do you know birth time? y/n: ").lower()
        if use_time == 'y':
            while True:
                time_str = input("Enter time HH:MM (24-hour): ").strip()
                try:
                    birth_time = datetime.strptime(time_str, "%H:%M").time()
                    birth_datetime = datetime.combine(birthdate, birth_time)
                    break
                except ValueError:
                    print("Invalid time format. Use HH:MM like 14:30")
        else:
            birth_datetime = datetime.combine(birthdate, datetime.min.time())
            print("Using 00:00 as birth time")

        now = datetime.now()
        if birth_datetime > now:
            print("Error: Birth datetime cannot be in the future")
            return

        delta = now - birth_datetime
        total_seconds = int(delta.total_seconds())

        years = total_seconds // (365.25 * 24 * 3600)
        remaining = total_seconds % (365.25 * 24 * 3600)
        days = int(remaining // (24 * 3600))
        remaining = remaining % (24 * 3600)
        hours = int(remaining // 3600)
        remaining = remaining % 3600
        minutes = int(remaining // 60)
        seconds = int(remaining % 60)

        # More precise Y/M/D
        years_p, months_p, days_p, _ = self.calculate_age_precise(birthdate, now.date())

        print("\n" + "-" * 55)
        print(f"Name: {name}")
        print(f"Born: {birth_datetime.strftime('%B %d, %Y at %H:%M:%S')}")
        print(f"Exact Age: {years_p} years, {months_p} months, {days_p} days")
        print(f" {hours} hours, {minutes} minutes, {seconds} seconds")
        print(f"Total Seconds Alive: {total_seconds:,}")
        print("-" * 55)

        self.add_to_history({
            "name": name,
            "birthdate": birthdate.isoformat(),
            "age_string": f"{years_p}y {months_p}m {days_p}d {hours}h {minutes}m {seconds}s",
            "total_seconds": total_seconds
        })

    # ---------------- Feature 3: Birthday Countdown ----------------
    def birthday_countdown(self):
        """Days until next birthday"""
        print("\n--- Next Birthday Countdown ---")
        name = self.get_name()
        birthdate = self.get_date_input("Birthdate")
        today = date.today()

        # Next birthday this year or next year
        this_year_birthday = date(today.year, birthdate.month, birthdate.day)
        if this_year_birthday >= today:
            next_birthday = this_year_birthday
        else:
            next_birthday = date(today.year + 1, birthdate.month, birthdate.day)

        days_until = (next_birthday - today).days
        age_on_next = next_birthday.year - birthdate.year

        print("\n" + "-" * 50)
        print(f"Name: {name}")
        print(f"Next Birthday: {next_birthday.strftime('%A, %B %d, %Y')}")
        print(f"Days Until: {days_until} days")
        print(f"You will turn: {age_on_next} years old")
        print(f"Zodiac: {self.get_zodiac(birthdate)}")
        print("-" * 50)

        if days_until == 0:
            print("🎉 TODAY IS THE BIRTHDAY! 🎉")

    # ---------------- Feature 4: Day Born + Zodiac ----------------
    def day_and_zodiac(self):
        """Show day of week born and zodiac details"""
        print("\n--- Day Born & Zodiac ---")
        name = self.get_name()
        birthdate = self.get_date_input("Birthdate")

        day_name = self.get_day_of_week(birthdate)
        zodiac = self.get_zodiac(birthdate)

        print("\n" + "-" * 45)
        print(f"Name: {name}")
        print(f"Born: {birthdate.strftime('%B %d, %Y')}")
        print(f"Day of Week: {day_name}")
        print(f"Zodiac Sign: {zodiac}")
        print("-" * 45)

        # Fun fact about day
        day_facts = {
            "Monday": "Monday's child is fair of face",
            "Tuesday": "Tuesday's child is full of grace",
            "Wednesday": "Wednesday's child is full of woe",
            "Thursday": "Thursday's child has far to go",
            "Friday": "Friday's child is loving and giving",
            "Saturday": "Saturday's child works hard for a living",
            "Sunday": "Sunday's child is bonny and blithe"
        }
        print(f"Rhyme: {day_facts.get(day_name, '')}")

    # ---------------- Feature 5: Age on Planets ----------------
    def age_on_planets(self):
        """Calculate age on other planets"""
        print("\n--- Age on Other Planets ---")
        name = self.get_name()
        birthdate = self.get_date_input("Birthdate")
        today = date.today()

        earth_days = (today - birthdate).days
        earth_years = earth_days / 365.25

        print(f"\n{name} has been alive {earth_days:,} Earth days")
        print(f"That's {earth_years:.2f} Earth years")
        print("\nOn other planets, you would be:")
        print("-" * 45)
        print(f"{'Planet':<12} | {'Age in Years':>15} | {'Days':>12}")
        print("-" * 45)

        for planet, orbital_days in self.planets.items():
            planet_years = earth_days / orbital_days
            planet_days = earth_days # Days are same, years differ
            print(f"{planet:<12} | {planet_years:>15.2f} | {planet_days:>12,}")
        print("-" * 45)
        print("Note: A 'year' is one orbit around the Sun")

    # ---------------- Feature 6: Milestones ----------------
    def milestone_tracker(self):
        """Check upcoming milestones"""
        print("\n--- Milestone Tracker ---")
        name = self.get_name()
        birthdate = self.get_date_input("Birthdate")
        today = date.today()
        days_alive = (today - birthdate).days
        seconds_alive = days_alive * 24 * 3600

        print(f"\n{name} has been alive {days_alive:,} days")
        print("\nMilestone Progress:")
        print("-" * 55)

        for key, milestone in self.milestones.items():
            m_type = milestone["type"]
            m_value = milestone["value"]
            m_name = milestone["name"]

            if m_type == "days":
                if days_alive >= m_value:
                    days_ago = days_alive - m_value
                    milestone_date = birthdate + timedelta(days=m_value)
                    print(f"✓ {m_name}: Reached {days_ago:,} days ago on {milestone_date}")
                else:
                    days_left = m_value - days_alive
                    milestone_date = birthdate + timedelta(days=m_value)
                    print(f" {m_name}: In {days_left:,} days on {milestone_date}")

            elif m_type == "seconds":
                if seconds_alive >= m_value:
                    sec_ago = seconds_alive - m_value
                    days_ago = sec_ago // 86400
                    print(f"✓ {m_name}: Reached {days_ago:,} days ago")
                else:
                    sec_left = m_value - seconds_alive
                    days_left = sec_left // 86400
                    milestone_datetime = datetime.combine(birthdate, datetime.min.time()) + timedelta(seconds=m_value)
                    print(f" {m_name}: In {days_left:,} days on {milestone_datetime.strftime('%Y-%m-%d')}")

            elif m_type == "years":
                years_now, _, _ = self.calculate_age_precise(birthdate)
                if years_now >= m_value:
                    years_ago = years_now - m_value
                    print(f"✓ {m_name}: Reached {years_ago} years ago")
                else:
                    years_left = m_value - years_now
                    print(f" {m_name}: In {years_left} years")
        print("-" * 55)

    # ---------------- Feature 7: Compare Ages ----------------
    def compare_ages(self):
        """Compare two people's ages"""
        print("\n--- Compare Two Ages ---")
        print("Person 1:")
        name1 = self.get_name()
        birthdate1 = self.get_date_input("Birthdate for Person 1")

        print("\nPerson 2:")
        name2 = self.get_name()
        birthdate2 = self.get_date_input("Birthdate for Person 2")

        y1, m1, d1, total1 = self.calculate_age_precise(birthdate1)
        y2, m2, d2, total2 = self.calculate_age_precise(birthdate2)

        print("\n" + "-" * 55)
        print(f"{name1}: {y1}y {m1}m {d1}d ({total1:,} days) | Born {birthdate1}")
        print(f"{name2}: {y2}y {m2}m {d2}d ({total2:,} days) | Born {birthdate2}")
        print("-" * 55)

        diff_days = abs(total1 - total2)
        diff_years = diff_days // 365
        diff_months = (diff_days % 365) // 30

        if total1 > total2:
            print(f"{name1} is older by {diff_years} years, {diff_months} months ({diff_days:,} days)")
        elif total2 > total1:
            print(f"{name2} is older by {diff_years} years, {diff_months} months ({diff_days:,} days)")
        else:
            print("They are the same age!")

    # ---------------- Feature 8: Age Difference ----------------
    def age_difference(self):
        """Difference between any two dates"""
        print("\n--- Age Difference Between Two Dates ---")
        date1 = self.get_date_input("First date")
        date2 = self.get_date_input("Second date")

        if date1 > date2:
            date1, date2 = date2, date1

        years, months, days, total_days = self.calculate_age_precise(date1, date2)

        print("\n" + "-" * 45)
        print(f"From: {date1.strftime('%B %d, %Y')}")
        print(f"To: {date2.strftime('%B %d, %Y')}")
        print(f"Difference: {years} years, {months} months, {days} days")
        print(f"Total Days: {total_days:,}")
        print(f"Total Weeks: {total_days // 7:,}")
        print(f"Total Hours: {total_days * 24:,}")
        print("-" * 45)

    # ---------------- History & Milestones Management ----------------
    def view_history(self):
        """Show recent calculations"""
        if not self.history:
            print("\nNo history yet. Calculate something first!")
            return

        print("\n--- History: Last 15 ---")
        for i, entry in enumerate(self.history[-15:], 1):
            name = entry.get('name', 'Anonymous')
            age_str = entry.get('age_string', 'N/A')
            print(f"{i}. [{entry['timestamp']}] {name}: {age_str}")
        print("-" * 40)

    def add_custom_milestone(self):
        """Let user add milestone like '20000 days'"""
        print("\n--- Add Custom Milestone ---")
        name = input("Milestone name: ").strip()
        if not name:
            print("Name cannot be empty.")
            return

        print("Type: 1. Days 2. Years 3. Seconds")
        type_choice = input("Pick 1-3: ").strip()
        type_map = {"1": "days", "2": "years", "3": "seconds"}
        if type_choice not in type_map:
            print("Invalid type.")
            return

        m_type = type_map[type_choice]
        value = self.get_int(f"Enter number of {m_type}: ")

        key = name.lower().replace(" ", "_")
        self.milestones[key] = {"name": name, "type": m_type, "value": value}
        self.save_milestones()
        print(f"Added milestone: {name}")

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
        print("Welcome to Age Calculator Deluxe!")
        print("Calculate exact age, zodiac, planetary age, and more.")
        print("Type 'last' when entering birthdate to reuse last entry.")

        while True:
            self.display_menu()
            choice = input("Choose 1-12: ").strip()

            if choice == "1":
                self.calculate_exact_age()
            elif choice == "2":
                self.live_age()
            elif choice == "3":
                self.birthday_countdown()
            elif choice == "4":
                self.day_and_zodiac()
            elif choice == "5":
                self.age_on_planets()
            elif choice == "6":
                self.milestone_tracker()
            elif choice == "7":
                self.compare_ages()
            elif choice == "8":
                self.age_difference()
            elif choice == "9":
                self.view_history()
            elif choice == "10":
                self.add_custom_milestone()
            elif choice == "11":
                self.clear_history()
            elif choice == "12":
                print("\nTime flies! Goodbye!")
                break
            else:
                print("Please pick 1-12.")

            input("\nPress Enter to continue...")

if __name__ == "__main__":
    calc = AgeCalculator()
    calc.run()