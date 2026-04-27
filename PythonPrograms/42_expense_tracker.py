import json
import os
import csv
from datetime import datetime, date, timedelta
from collections import Counter, defaultdict

EXPENSES_FILE = "expenses.json"
CATEGORIES_FILE = "categories.json"

class ExpenseTracker:
    """Full featured expense tracker with categories, budgets, and reports"""

    def __init__(self):
        self.expenses = self.load_expenses()
        self.categories = self.load_categories()
        self.next_id = self.get_next_id()

    def load_expenses(self):
        """Load expenses from JSON file"""
        if os.path.exists(EXPENSES_FILE):
            try:
                with open(EXPENSES_FILE, "r", encoding="utf-8") as f:
                    return json.load(f)
            except json.JSONDecodeError:
                print("Warning: Could not read expenses.json, starting fresh")
                return []
        return []

    def save_expenses(self):
        """Save expenses to JSON"""
        with open(EXPENSES_FILE, "w", encoding="utf-8") as f:
            json.dump(self.expenses, f, indent=2, ensure_ascii=False)

    def load_categories(self):
        """Load custom categories or use defaults"""
        default_categories = [
            "Food", "Transport", "Bills", "Shopping", "Entertainment",
            "Health", "Education", "Travel", "Groceries", "Other"
        ]
        if os.path.exists(CATEGORIES_FILE):
            try:
                with open(CATEGORIES_FILE, 'r') as f:
                    loaded = json.load(f)
                    return sorted(list(set(default_categories + loaded)))
            except:
                return default_categories
        return default_categories

    def save_categories(self):
        """Save categories"""
        with open(CATEGORIES_FILE, "w") as f:
            json.dump(self.categories, f, indent=2)

    def get_next_id(self):
        """Get next available ID"""
        if not self.expenses:
            return 1
        return max(expense['id'] for expense in self.expenses) + 1

    def display_menu(self):
        """Main menu"""
        total_spent = sum(e['amount'] for e in self.expenses)
        this_month = self.get_month_total()
        count = len(self.expenses)

        print("\n" + "="*60)
        print(" EXPENSE TRACKER")
        print("="*60)
        print(f"Total Expenses: {count} | All Time: ₹{total_spent:,.2f} | This Month: ₹{this_month:,.2f}")
        print("-" * 60)
        print("1. Add Expense")
        print("2. View All Expenses")
        print("3. View This Month")
        print("4. Search Expenses")
        print("5. Filter by Category")
        print("6. Edit Expense")
        print("7. Delete Expense")
        print("8. Monthly Report")
        print("9. Category Breakdown")
        print("10. Set Monthly Budget")
        print("11. Export to CSV")
        print("12. Import from CSV")
        print("13. Stats & Summary")
        print("14. Manage Categories")
        print("15. Quit")
        print("="*60)

    def get_input(self, prompt, allow_empty=False):
        """Get user input with validation"""
        while True:
            value = input(prompt).strip()
            if value or allow_empty:
                return value
            print("Input cannot be empty.")

    def get_float(self, prompt, min_val=0.01):
        """Get positive float for amount"""
        while True:
            try:
                val = float(input(prompt).strip())
                if val >= min_val:
                    return round(val, 2)
                print(f"Amount must be at least ₹{min_val}")
            except ValueError:
                print("Invalid amount. Enter a number like 250.50")

    def get_date(self, prompt="Enter date YYYY-MM-DD or 'today': "):
        """Parse date input with shortcuts"""
        while True:
            user_input = input(prompt).strip().lower()
            if user_input == "" or user_input == "today":
                return date.today().isoformat()
            if user_input == "yesterday":
                return (date.today() - timedelta(days=1)).isoformat()
            try:
                # Validate format
                datetime.strptime(user_input, "%Y-%m-%d")
                return user_input
            except ValueError:
                print("Invalid format. Use YYYY-MM-DD, 'today', 'yesterday', or Enter for today")

    def get_category(self):
        """Select or add category"""
        print("\nCategories:")
        for i, cat in enumerate(self.categories, 1):
            print(f"{i}. {cat}")
        print(f"{len(self.categories) + 1}. Add New Category")

        choice = self.get_int(f"Pick 1-{len(self.categories) + 1}: ", 1, len(self.categories) + 1)

        if choice <= len(self.categories):
            return self.categories[choice - 1]
        else:
            new_cat = self.get_input("New category name: ")
            if new_cat and new_cat not in self.categories:
                self.categories.append(new_cat)
                self.categories.sort()
                self.save_categories()
                return new_cat
            return "Other"

    def get_int(self, prompt, min_val=None, max_val=None):
        """Get integer with range validation"""
        while True:
            try:
                val = int(input(prompt).strip())
                if min_val is not None and val < min_val:
                    print(f"Must be at least {min_val}")
                    continue
                if max_val is not None and val > max_val:
                    print(f"Must be at most {max_val}")
                    continue
                return val
            except ValueError:
                print("Invalid number.")

    # ---------------- Feature 1: Add Expense ----------------
    def add_expense(self):
        """Add new expense"""
        print("\n--- Add New Expense ---")
        amount = self.get_float("Amount ₹: ")
        description = self.get_input("Description: ")
        category = self.get_category()
        expense_date = self.get_date()
        payment_method = self.get_input("Payment method Cash/Card/UPI/etc: ", allow_empty=True)

        expense = {
            "id": self.next_id,
            "amount": amount,
            "description": description,
            "category": category,
            "date": expense_date,
            "payment_method": payment_method if payment_method else "N/A",
            "created": datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        }

        self.expenses.append(expense)
        self.next_id += 1
        self.save_expenses()

        print(f"\nAdded: [{expense['id']}] ₹{amount:.2f} - {description}")
        print(f"Category: {category} | Date: {expense_date}")

        # Check budget warning
        self.check_budget_warning(expense_date[:7]) # YYYY-MM

    # ---------------- Feature 2: View All ----------------
    def format_expense(self, expense):
        """Format expense for display"""
        date_obj = datetime.strptime(expense['date'], "%Y-%m-%d")
        day_name = date_obj.strftime("%a") # Mon, Tue, etc

        return (f"[{expense['id']:3}] ₹{expense['amount']:>8.2f} | {expense['date']} {day_name} | "
                f"{expense['category']:<13} | {expense['description'][:35]}")

    def view_all_expenses(self):
        """Display all expenses sorted by date newest first"""
        if not self.expenses:
            print("\nNo expenses yet. Add some first!")
            return

        # Sort by date descending, then by id
        sorted_expenses = sorted(self.expenses, key=lambda x: (x['date'], x['id']), reverse=True)
        total = sum(e['amount'] for e in sorted_expenses)

        print(f"\n--- All Expenses ({len(sorted_expenses)}) ---")
        print("-" * 80)
        for expense in sorted_expenses:
            print(self.format_expense(expense))
        print("-" * 80)
        print(f"Total: ₹{total:,.2f}")
        print("-" * 80)

    # ---------------- Feature 3: View This Month ----------------
    def get_month_total(self, year_month=None):
        """Get total for specific month YYYY-MM"""
        if year_month is None:
            year_month = date.today().strftime("%Y-%m")

        return sum(e['amount'] for e in self.expenses if e['date'].startswith(year_month))

    def view_this_month(self):
        """Show current month expenses"""
        current_month = date.today().strftime("%Y-%m")
        month_name = date.today().strftime("%B %Y")

        month_expenses = [e for e in self.expenses if e['date'].startswith(current_month)]

        if not month_expenses:
            print(f"\nNo expenses for {month_name} yet.")
            return

        # Sort by date
        month_expenses.sort(key=lambda x: x['date'])
        total = sum(e['amount'] for e in month_expenses)

        print(f"\n--- {month_name} Expenses ({len(month_expenses)}) ---")
        print("-" * 80)
        for expense in month_expenses:
            print(self.format_expense(expense))
        print("-" * 80)
        print(f"Month Total: ₹{total:,.2f}")

        # Show budget if set
        self.show_budget_status(current_month)
        print("-" * 80)

    # ---------------- Feature 4-5: Search/Filter ----------------
    def search_expenses(self):
        """Search by description or category"""
        print("\n--- Search Expenses ---")
        keyword = self.get_input("Search keyword: ").lower()
        if not keyword:
            return

        results = []
        for expense in self.expenses:
            searchable = " ".join([
                expense['description'],
                expense['category'],
                expense['payment_method']
            ]).lower()

            if keyword in searchable:
                results.append(expense)

        if not results:
            print(f"No expenses found matching '{keyword}'")
            return

        total = sum(e['amount'] for e in results)
        print(f"\n--- Found {len(results)} Results ---")
        print("-" * 80)
        for expense in sorted(results, key=lambda x: x['date'], reverse=True):
            print(self.format_expense(expense))
        print("-" * 80)
        print(f"Total: ₹{total:,.2f}")

    def filter_by_category(self):
        """Show expenses for one category"""
        if not self.expenses:
            print("\nNo expenses yet.")
            return

        print("\n--- Filter by Category ---")
        for i, cat in enumerate(self.categories, 1):
            count = sum(1 for e in self.expenses if e['category'] == cat)
            if count > 0:
                print(f"{i}. {cat} ({count})")

        cat_name = self.get_input("\nEnter category name: ")
        filtered = [e for e in self.expenses if e['category'].lower() == cat_name.lower()]

        if not filtered:
            print(f"No expenses found for category '{cat_name}'")
            return

        total = sum(e['amount'] for e in filtered)
        print(f"\n--- Category: {cat_name} ({len(filtered)}) ---")
        print("-" * 80)
        for expense in sorted(filtered, key=lambda x: x['date'], reverse=True):
            print(self.format_expense(expense))
        print("-" * 80)
        print(f"Category Total: ₹{total:,.2f}")

    # ---------------- Features 6-7: Edit/Delete ----------------
    def find_expense_by_id(self, expense_id):
        """Find expense by ID"""
        for expense in self.expenses:
            if expense['id'] == expense_id:
                return expense
        return None

    def edit_expense(self):
        """Edit existing expense"""
        print("\n--- Edit Expense ---")
        expense_id = self.get_int("Enter expense ID to edit: ")
        expense = self.find_expense_by_id(expense_id)

        if not expense:
            print(f"Expense {expense_id} not found.")
            return

        print(f"\nEditing: {expense['description']} - ₹{expense['amount']}")
        print("Press Enter to keep current value")

        new_amount = input(f"Amount [{expense['amount']}]: ").strip()
        if new_amount:
            try:
                expense['amount'] = round(float(new_amount), 2)
            except ValueError:
                print("Invalid amount, keeping old value")

        new_desc = input(f"Description [{expense['description']}]: ").strip()
        if new_desc:
            expense['description'] = new_desc

        new_date = input(f"Date [{expense['date']}]: ").strip()
        if new_date:
            try:
                datetime.strptime(new_date, "%Y-%m-%d")
                expense['date'] = new_date
            except ValueError:
                print("Invalid date format, keeping old value")

        print("Update category? y/n: ", end="")
        if input().lower() == 'y':
            expense['category'] = self.get_category()

        self.save_expenses()
        print("Updated.")

    def delete_expense(self):
        """Delete expense"""
        print("\n--- Delete Expense ---")
        expense_id = self.get_int("Enter expense ID to delete: ")
        expense = self.find_expense_by_id(expense_id)

        if not expense:
            print(f"Expense {expense_id} not found.")
            return

        print(f"Delete: ₹{expense['amount']:.2f} - {expense['description']} on {expense['date']}?")
        confirm = input("y/n: ").lower()
        if confirm == 'y':
            self.expenses.remove(expense)
            self.save_expenses()
            print("Deleted.")
        else:
            print("Cancelled.")

    # ---------------- Feature 8: Monthly Report ----------------
    def monthly_report(self):
        """Detailed monthly breakdown"""
        print("\n--- Monthly Report ---")
        year_month = self.get_input("Enter YYYY-MM or 'this' for current month: ").strip()

        if year_month == "" or year_month == "this":
            year_month = date.today().strftime("%Y-%m")

        try:
            year, month = map(int, year_month.split('-'))
            month_name = datetime(year, month, 1).strftime("%B %Y")
        except:
            print("Invalid format. Use YYYY-MM")
            return

        month_expenses = [e for e in self.expenses if e['date'].startswith(year_month)]

        if not month_expenses:
            print(f"\nNo expenses for {month_name}")
            return

        total = sum(e['amount'] for e in month_expenses)

        # Category breakdown
        cat_totals = defaultdict(float)
        for e in month_expenses:
            cat_totals[e['category']] += e['amount']

        # Daily breakdown
        daily_totals = defaultdict(float)
        for e in month_expenses:
            daily_totals[e['date']] += e['amount']

        print("\n" + "="*60)
        print(f" MONTHLY REPORT: {month_name}")
        print("="*60)
        print(f"Total Spent: ₹{total:,.2f}")
        print(f"Transactions: {len(month_expenses)}")
        print(f"Average per Day: ₹{total/len(daily_totals):,.2f}")
        print(f"Average per Transaction: ₹{total/len(month_expenses):,.2f}")

        print(f"\nBy Category:")
        print("-" * 40)
        for cat, amt in sorted(cat_totals.items(), key=lambda x: x[1], reverse=True):
            pct = (amt / total) * 100
            bar = '█' * int(pct / 5) # Scale bar
            print(f"{cat:<15} ₹{amt:>8.2f} ({pct:>5.1f}%) {bar}")

        print(f"\nTop 5 Spending Days:")
        print("-" * 40)
        for day, amt in sorted(daily_totals.items(), key=lambda x: x[1], reverse=True)[:5]:
            day_name = datetime.strptime(day, "%Y-%m-%d").strftime("%a %d")
            print(f"{day_name}: ₹{amt:>8.2f}")

        self.show_budget_status(year_month)
        print("="*60)

    # ---------------- Feature 9: Category Breakdown ----------------
    def category_breakdown(self):
        """All time breakdown by category"""
        if not self.expenses:
            print("\nNo expenses yet.")
            return

        cat_totals = defaultdict(float)
        cat_counts = Counter()

        for e in self.expenses:
            cat_totals[e['category']] += e['amount']
            cat_counts[e['category']] += 1

        total = sum(cat_totals.values())

        print("\n--- Category Breakdown: All Time ---")
        print("-" * 55)
        print(f"{'Category':<15} | {'Amount':>10} | {'Count':>6} | {'%':>6}")
        print("-" * 55)

        for cat, amt in sorted(cat_totals.items(), key=lambda x: x[1], reverse=True):
            count = cat_counts[cat]
            pct = (amt / total) * 100
            print(f"{cat:<15} | ₹{amt:>9.2f} | {count:>6} | {pct:>5.1f}%")

        print("-" * 55)
        print(f"{'TOTAL':<15} | ₹{total:>9.2f} | {len(self.expenses):>6} | 100.0%")
        print("-" * 55)

    # ---------------- Feature 10: Budget ----------------
    def set_monthly_budget(self):
        """Set budget for current month"""
        print("\n--- Set Monthly Budget ---")
        current_month = date.today().strftime("%Y-%m")
        month_name = date.today().strftime("%B %Y")

        # Check if budget exists
        budget_key = f"budget_{current_month}"
        current_budget = None
        for e in self.expenses:
            if e.get('budget_month') == current_month:
                current_budget = e.get('budget_amount')
                break

        if current_budget:
            print(f"Current budget for {month_name}: ₹{current_budget:,.2f}")

        new_budget = self.get_float(f"Set budget for {month_name} ₹: ")

        # Store budget as special expense entry with amount 0
        # Remove old budget for this month if exists
        self.expenses = [e for e in self.expenses if e.get('budget_month')!= current_month]

        budget_expense = {
            "id": self.next_id,
            "amount": 0, # Not counted in totals
            "description": f"Monthly Budget for {month_name}",
            "category": "Budget",
            "date": f"{current_month}-01",
            "payment_method": "N/A",
            "created": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
            "budget_month": current_month,
            "budget_amount": new_budget
        }

        self.expenses.append(budget_expense)
        self.next_id += 1
        self.save_expenses()
        print(f"Budget set: ₹{new_budget:,.2f} for {month_name}")

    def get_budget(self, year_month):
        """Get budget for month"""
        for e in self.expenses:
            if e.get('budget_month') == year_month:
                return e.get('budget_amount', 0)
        return None

    def check_budget_warning(self, year_month):
        """Warn if over budget"""
        budget = self.get_budget(year_month)
        if budget:
            spent = self.get_month_total(year_month)
            if spent > budget:
                print(f"\n⚠️ WARNING: Over budget by ₹{spent - budget:,.2f}!")
            elif spent > budget * 0.9:
                print(f"\n⚠️ Warning: {spent/budget*100:.1f}% of budget used")

    def show_budget_status(self, year_month):
        """Show budget vs spent"""
        budget = self.get_budget(year_month)
        if budget:
            spent = self.get_month_total(year_month)
            remaining = budget - spent
            pct = (spent / budget * 100) if budget > 0 else 0
            print(f"\nBudget: ₹{budget:,.2f} | Spent: ₹{spent:,.2f} | "
                  f"Remaining: ₹{remaining:,.2f} ({pct:.1f}%)")

    # ---------------- Features 11-12: Import/Export ----------------
    def export_to_csv(self):
        """Export to CSV file"""
        if not self.expenses:
            print("\nNo expenses to export.")
            return

        filename = f"expenses_{datetime.now().strftime('%Y%m%d_%H%M%S')}.csv"

        try:
            with open(filename, 'w', newline='', encoding='utf-8') as f:
                writer = csv.writer(f)
                writer.writerow(['ID', 'Date', 'Amount', 'Category', 'Description', 'Payment Method'])
                for e in sorted(self.expenses, key=lambda x: x['date']):
                    writer.writerow([
                        e['id'],
                        e['date'],
                        e['amount'],
                        e['category'],
                        e['description'],
                        e['payment_method']
                    ])
            print(f"\nExported {len(self.expenses)} expenses to: {filename}")
        except Exception as e:
            print(f"Error exporting: {e}")

    def import_from_csv(self):
        """Import from CSV file"""
        print("\n--- Import from CSV ---")
        print("Expected format: Date,Amount,Category,Description,Payment Method")
        print("Date format: YYYY-MM-DD")
        filepath = self.get_input("Enter path to.csv file: ")

        if not os.path.exists(filepath):
            print(f"File not found: {filepath}")
            return

        imported = 0
        skipped = 0

        try:
            with open(filepath, 'r', encoding='utf-8') as f:
                reader = csv.reader(f)
                header = next(reader, None) # Skip header

                for row_num, row in enumerate(reader, 2): # Start at 2 for line number
                    if len(row) < 4:
                        print(f"Line {row_num}: Not enough columns, skipping")
                        skipped += 1
                        continue

                    try:
                        date_str, amount_str, category, description = row[0], row[1], row[2], row[3]
                        payment = row[4] if len(row) > 4 else "N/A"

                        # Validate
                        datetime.strptime(date_str, "%Y-%m-%d")
                        amount = round(float(amount_str), 2)
                        if amount <= 0:
                            raise ValueError("Amount must be positive")

                        expense = {
                            "id": self.next_id,
                            "amount": amount,
                            "description": description,
                            "category": category if category in self.categories else "Other",
                            "date": date_str,
                            "payment_method": payment,
                            "created": datetime.now().strftime("%Y-%m-%d %H:%M:%S")
                        }

                        self.expenses.append(expense)
                        self.next_id += 1
                        imported += 1

                    except (ValueError, IndexError) as e:
                        print(f"Line {row_num}: Error - {e}, skipping")
                        skipped += 1

            self.save_expenses()
            print(f"\nImport complete: {imported} imported, {skipped} skipped")

        except Exception as e:
            print(f"Error importing: {e}")

    # ---------------- Feature 13: Stats ----------------
    def show_stats(self):
        """Comprehensive statistics"""
        if not self.expenses:
            print("\nNo expenses yet.")
            return

        total = sum(e['amount'] for e in self.expenses)
        count = len(self.expenses)
        avg_transaction = total / count

        # Date range
        dates = [datetime.strptime(e['date'], "%Y-%m-%d").date() for e in self.expenses]
        first_date = min(dates)
        last_date = max(dates)
        days_span = (last_date - first_date).days + 1
        avg_per_day = total / days_span if days_span > 0 else total

        # This month
        this_month = self.get_month_total()

        # Top category
        cat_totals = defaultdict(float)
        for e in self.expenses:
            cat_totals[e['category']] += e['amount']
        top_category = max(cat_totals.items(), key=lambda x: x[1])

        # Largest expense
        largest = max(self.expenses, key=lambda x: x['amount'])

        print("\n" + "="*60)
        print(" STATISTICS & SUMMARY")
        print("="*60)
        print(f"Total Spent: ₹{total:,.2f}")
        print(f"Total Transactions: {count}")
        print(f"Date Range: {first_date} to {last_date} ({days_span} days)")
        print(f"Average per Transaction: ₹{avg_transaction:,.2f}")
        print(f"Average per Day: ₹{avg_per_day:,.2f}")
        print(f"\nThis Month: ₹{this_month:,.2f}")
        print(f"\nTop Category: {top_category[0]} (₹{top_category[1]:,.2f})")
        print(f"Largest Expense: ₹{largest['amount']:.2f} - {largest['description'][:30]}")
        print("="*60)

    # ---------------- Feature 14: Manage Categories ----------------
    def manage_categories(self):
        """Add or remove categories"""
        print("\n--- Manage Categories ---")
        print("Current categories:")
        for i, cat in enumerate(self.categories, 1):
            count = sum(1 for e in self.expenses if e['category'] == cat)
            print(f"{i}. {cat} ({count} expenses)")

        print("\n1. Add Category 2. Rename Category 3. Back")
        choice = input("Pick 1-3: ").strip()

        if choice == "1":
            new_cat = self.get_input("New category name: ")
            if new_cat and new_cat not in self.categories:
                self.categories.append(new_cat)
                self.categories.sort()
                self.save_categories()
                print(f"Added: {new_cat}")
            else:
                print("Invalid or duplicate category")
        elif choice == "2":
            old_name = self.get_input("Category to rename: ")
            if old_name in self.categories:
                new_name = self.get_input("New name: ")
                if new_name and new_name not in self.categories:
                    # Update all expenses with this category
                    for e in self.expenses:
                        if e['category'] == old_name:
                            e['category'] = new_name
                    # Update category list
                    idx = self.categories.index(old_name)
                    self.categories[idx] = new_name
                    self.save_categories()
                    self.save_expenses()
                    print(f"Renamed {old_name} to {new_name}")
                else:
                    print("Invalid or duplicate new name")
            else:
                print("Category not found")
        else:
            return

    def run(self):
        """Main program loop"""
        print("Welcome to Expense Tracker!")
        print("Track spending, set budgets, analyze by category.")

        while True:
            self.display_menu()
            choice = input("Choose 1-15: ").strip()

            if choice == "1":
                self.add_expense()
            elif choice == "2":
                self.view_all_expenses()
            elif choice == "3":
                self.view_this_month()
            elif choice == "4":
                self.search_expenses()
            elif choice == "5":
                self.filter_by_category()
            elif choice == "6":
                self.edit_expense()
            elif choice == "7":
                self.delete_expense()
            elif choice == "8":
                self.monthly_report()
            elif choice == "9":
                self.category_breakdown()
            elif choice == "10":
                self.set_monthly_budget()
            elif choice == "11":
                self.export_to_csv()
            elif choice == "12":
                self.import_from_csv()
            elif choice == "13":
                self.show_stats()
            elif choice == "14":
                self.manage_categories()
            elif choice == "15":
                print("\nData saved to expenses.json. Goodbye!")
                break
            else:
                print("Please pick 1-15.")

            input("\nPress Enter to continue...")

if __name__ == "__main__":
    app = ExpenseTracker()
    app.run()