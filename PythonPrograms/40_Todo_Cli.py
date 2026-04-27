import json
import os
import sys
from datetime import datetime, date, timedelta
from collections import Counter

TODO_FILE = "todos.json"

class TodoList:
    """Full featured To-Do List CLI with priorities, due dates, and stats"""

    def __init__(self):
        self.todos = self.load_todos()
        self.next_id = self.get_next_id()

    def load_todos(self):
        """Load todos from JSON file"""
        if os.path.exists(TODO_FILE):
            try:
                with open(TODO_FILE, "r", encoding="utf-8") as f:
                    return json.load(f)
            except json.JSONDecodeError:
                print("Warning: Could not read todos.json, starting fresh")
                return []
        return []

    def save_todos(self):
        """Save todos to JSON"""
        with open(TODO_FILE, "w", encoding="utf-8") as f:
            json.dump(self.todos, f, indent=2, ensure_ascii=False)

    def get_next_id(self):
        """Get next available ID"""
        if not self.todos:
            return 1
        return max(todo['id'] for todo in self.todos) + 1

    def display_menu(self):
        """Main menu"""
        pending = sum(1 for t in self.todos if not t['completed'])
        completed = len(self.todos) - pending
        overdue = self.count_overdue()

        print("\n" + "="*60)
        print(" TO-DO LIST CLI")
        print("="*60)
        print(f"Total: {len(self.todos)} | Pending: {pending} | Done: {completed} | Overdue: {overdue}")
        print("-" * 60)
        print("1. Add Task")
        print("2. List Tasks: All/Pending/Done")
        print("3. Complete Task")
        print("4. Uncomplete Task")
        print("5. Delete Task")
        print("6. Edit Task")
        print("7. Set Priority: Low/Medium/High")
        print("8. Set Due Date")
        print("9. Search Tasks")
        print("10. Sort: By Priority/Date/Created")
        print("11. Show Overdue Tasks")
        print("12. Stats & Summary")
        print("13. Export to.txt file")
        print("14. Clear Completed")
        print("15. Quit")
        print("="*60)

    def get_input(self, prompt, allow_empty=False):
        """Get user input with validation"""
        while True:
            value = input(prompt).strip()
            if value or allow_empty:
                return value
            print("Input cannot be empty.")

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

    def get_date(self, prompt="Enter due date YYYY-MM-DD or 'today'/'tomorrow': "):
        """Parse date input with shortcuts"""
        while True:
            user_input = input(prompt).strip().lower()
            if user_input == "":
                return None
            if user_input == "today":
                return date.today().isoformat()
            if user_input == "tomorrow":
                return (date.today() + timedelta(days=1)).isoformat()
            try:
                # Validate format
                datetime.strptime(user_input, "%Y-%m-%d")
                return user_input
            except ValueError:
                print("Invalid format. Use YYYY-MM-DD, 'today', 'tomorrow', or Enter to skip")

    def get_priority(self):
        """Get priority level"""
        print("Priority: 1.Low 2.Medium 3.High")
        choice = self.get_int("Pick 1-3: ", 1, 3)
        return {1: "Low", 2: "Medium", 3: "High"}[choice]

    # ---------------- Feature 1: Add Task ----------------
    def add_task(self):
        """Add new todo item"""
        print("\n--- Add New Task ---")
        title = self.get_input("Task title: ")
        if not title:
            print("Cancelled.")
            return

        description = self.get_input("Description (optional): ", allow_empty=True)
        priority = self.get_priority()
        due_date = self.get_date()

        todo = {
            "id": self.next_id,
            "title": title,
            "description": description,
            "completed": False,
            "priority": priority,
            "due_date": due_date,
            "created": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
            "completed_at": None
        }

        self.todos.append(todo)
        self.next_id += 1
        self.save_todos()

        print(f"\nAdded: [{todo['id']}] {title}")
        if due_date:
            print(f"Due: {due_date} | Priority: {priority}")

    # ---------------- Feature 2: List Tasks ----------------
    def format_task(self, todo, show_index=False, index=0):
        """Format single task for display"""
        status = "✓" if todo['completed'] else "○"
        priority_map = {"Low": " ", "Medium": "!", "High": "!!"}
        prio = priority_map.get(todo['priority'], " ")

        # Check if overdue
        overdue = ""
        if todo['due_date'] and not todo['completed']:
            try:
                due = datetime.strptime(todo['due_date'], "%Y-%m-%d").date()
                if due < date.today():
                    overdue = " [OVERDUE]"
                elif due == date.today():
                    overdue = " [DUE TODAY]"
            except:
                pass

        id_str = f"[{todo['id']}]" if not show_index else f"{index}."
        due_str = f"Due: {todo['due_date']}" if todo['due_date'] else ""

        return f"{id_str} {status} {prio} {todo['title']}{overdue} {due_str}"

    def list_tasks(self):
        """List tasks with filters"""
        print("\n--- List Tasks ---")
        print("1. All 2. Pending 3. Completed")
        choice = input("Pick 1-3: ").strip()

        if choice == "2":
            filtered = [t for t in self.todos if not t['completed']]
            title = "Pending Tasks"
        elif choice == "3":
            filtered = [t for t in self.todos if t['completed']]
            title = "Completed Tasks"
        else:
            filtered = self.todos
            title = "All Tasks"

        if not filtered:
            print(f"\nNo {title.lower()} found.")
            return

        print(f"\n--- {title} ({len(filtered)}) ---")
        for todo in filtered:
            print(self.format_task(todo))
            if todo['description']:
                print(f" {todo['description'][:80]}")
        print("-" * 60)

    # ---------------- Features 3-6: Complete/Edit/Delete ----------------
    def find_task_by_id(self, task_id):
        """Find task by ID"""
        for todo in self.todos:
            if todo['id'] == task_id:
                return todo
        return None

    def complete_task(self):
        """Mark task as complete"""
        print("\n--- Complete Task ---")
        self.list_tasks()
        if not any(not t['completed'] for t in self.todos):
            print("No pending tasks to complete.")
            return

        task_id = self.get_int("Enter task ID to complete: ")
        todo = self.find_task_by_id(task_id)

        if not todo:
            print(f"Task {task_id} not found.")
            return
        if todo['completed']:
            print("Task already completed.")
            return

        todo['completed'] = True
        todo['completed_at'] = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        self.save_todos()
        print(f"Completed: {todo['title']}")

    def uncomplete_task(self):
        """Mark task as not complete"""
        print("\n--- Uncomplete Task ---")
        task_id = self.get_int("Enter task ID to uncomplete: ")
        todo = self.find_task_by_id(task_id)

        if not todo:
            print(f"Task {task_id} not found.")
            return
        if not todo['completed']:
            print("Task is not completed.")
            return

        todo['completed'] = False
        todo['completed_at'] = None
        self.save_todos()
        print(f"Uncompleted: {todo['title']}")

    def delete_task(self):
        """Delete task permanently"""
        print("\n--- Delete Task ---")
        task_id = self.get_int("Enter task ID to delete: ")
        todo = self.find_task_by_id(task_id)

        if not todo:
            print(f"Task {task_id} not found.")
            return

        confirm = input(f"Delete '{todo['title']}'? y/n: ").lower()
        if confirm == 'y':
            self.todos.remove(todo)
            self.save_todos()
            print("Deleted.")
        else:
            print("Cancelled.")

    def edit_task(self):
        """Edit task title or description"""
        print("\n--- Edit Task ---")
        task_id = self.get_int("Enter task ID to edit: ")
        todo = self.find_task_by_id(task_id)

        if not todo:
            print(f"Task {task_id} not found.")
            return

        print(f"Editing: {todo['title']}")
        print("Press Enter to keep current value")

        new_title = input(f"Title [{todo['title']}]: ").strip()
        if new_title:
            todo['title'] = new_title

        new_desc = input(f"Description [{todo['description']}]: ").strip()
        if new_desc or new_desc == "": # Allow clearing
            todo['description'] = new_desc

        self.save_todos()
        print("Updated.")

    # ---------------- Features 7-8: Priority & Due Date ----------------
    def set_priority(self):
        """Change task priority"""
        print("\n--- Set Priority ---")
        task_id = self.get_int("Enter task ID: ")
        todo = self.find_task_by_id(task_id)

        if not todo:
            print(f"Task {task_id} not found.")
            return

        print(f"Current priority: {todo['priority']}")
        todo['priority'] = self.get_priority()
        self.save_todos()
        print(f"Updated: {todo['title']} -> {todo['priority']}")

    def set_due_date(self):
        """Set or change due date"""
        print("\n--- Set Due Date ---")
        task_id = self.get_int("Enter task ID: ")
        todo = self.find_task_by_id(task_id)

        if not todo:
            print(f"Task {task_id} not found.")
            return

        print(f"Current due date: {todo['due_date'] or 'None'}")
        new_date = self.get_date("New due date (Enter to clear): ")
        todo['due_date'] = new_date
        self.save_todos()
        print(f"Updated: {todo['title']} -> Due: {new_date or 'None'}")

    # ---------------- Features 9-11: Search/Sort/Overdue ----------------
    def search_tasks(self):
        """Search tasks by keyword"""
        print("\n--- Search Tasks ---")
        keyword = self.get_input("Search keyword: ").lower()
        if not keyword:
            return

        results = []
        for todo in self.todos:
            if (keyword in todo['title'].lower() or
                keyword in todo['description'].lower()):
                results.append(todo)

        if not results:
            print(f"No tasks found matching '{keyword}'")
            return

        print(f"\n--- Found {len(results)} Results ---")
        for todo in results:
            print(self.format_task(todo))
        print("-" * 60)

    def sort_tasks(self):
        """Sort and display tasks"""
        print("\n--- Sort Tasks ---")
        print("1. By Priority: High->Low")
        print("2. By Due Date: Earliest first")
        print("3. By Created Date: Newest first")
        choice = input("Pick 1-3: ").strip()

        if choice == "1":
            priority_order = {"High": 0, "Medium": 1, "Low": 2}
            sorted_todos = sorted(self.todos, key=lambda x: priority_order.get(x['priority'], 3))
            title = "Sorted by Priority"
        elif choice == "2":
            # Sort by due date, None goes last
            sorted_todos = sorted(self.todos, key=lambda x: x['due_date'] or "9999-12-31")
            title = "Sorted by Due Date"
        elif choice == "3":
            sorted_todos = sorted(self.todos, key=lambda x: x['created'], reverse=True)
            title = "Sorted by Created Date"
        else:
            print("Invalid choice.")
            return

        print(f"\n--- {title} ---")
        for todo in sorted_todos:
            print(self.format_task(todo))
        print("-" * 60)

    def count_overdue(self):
        """Count overdue tasks"""
        count = 0
        today = date.today()
        for todo in self.todos:
            if todo['due_date'] and not todo['completed']:
                try:
                    due = datetime.strptime(todo['due_date'], "%Y-%m-%d").date()
                    if due < today:
                        count += 1
                except:
                    pass
        return count

    def show_overdue(self):
        """Show only overdue tasks"""
        print("\n--- Overdue Tasks ---")
        today = date.today()
        overdue = []

        for todo in self.todos:
            if todo['due_date'] and not todo['completed']:
                try:
                    due = datetime.strptime(todo['due_date'], "%Y-%m-%d").date()
                    if due < today:
                        days_overdue = (today - due).days
                        overdue.append((todo, days_overdue))
                except:
                    pass

        if not overdue:
            print("No overdue tasks! Great job!")
            return

        # Sort by most overdue first
        overdue.sort(key=lambda x: x[1], reverse=True)

        print(f"Found {len(overdue)} overdue tasks:")
        print("-" * 60)
        for todo, days in overdue:
            print(f"[{todo['id']}] {todo['title']} - {days} days overdue")
            print(f" Due: {todo['due_date']} | Priority: {todo['priority']}")
        print("-" * 60)

    # ---------------- Feature 12: Stats ----------------
    def show_stats(self):
        """Show statistics"""
        if not self.todos:
            print("\nNo tasks yet. Add some first!")
            return

        total = len(self.todos)
        completed = sum(1 for t in self.todos if t['completed'])
        pending = total - completed
        overdue = self.count_overdue()

        # Priority breakdown
        prio_counter = Counter(t['priority'] for t in self.todos)

        # Due date breakdown
        with_due = sum(1 for t in self.todos if t['due_date'])
        no_due = total - with_due

        # Completion rate
        completion_rate = (completed / total * 100) if total > 0 else 0

        # Average completion time
        completion_times = []
        for t in self.todos:
            if t['completed'] and t['completed_at']:
                try:
                    created = datetime.strptime(t['created'], "%Y-%m-%d %H:%M:%S")
                    completed_at = datetime.strptime(t['completed_at'], "%Y-%m-%d %H:%M:%S")
                    delta = completed_at - created
                    completion_times.append(delta.total_seconds() / 3600) # hours
                except:
                    pass

        avg_completion = sum(completion_times) / len(completion_times) if completion_times else 0

        print("\n" + "="*50)
        print(" STATISTICS")
        print("="*50)
        print(f"Total Tasks: {total}")
        print(f"Completed: {completed} ({completion_rate:.1f}%)")
        print(f"Pending: {pending}")
        print(f"Overdue: {overdue}")
        print(f"\nBy Priority:")
        for prio in ["High", "Medium", "Low"]:
            count = prio_counter.get(prio, 0)
            print(f" {prio:<8}: {count}")
        print(f"\nDue Dates:")
        print(f" With Due Date: {with_due}")
        print(f" No Due Date: {no_due}")
        if completion_times:
            if avg_completion < 24:
                print(f"\nAvg Completion Time: {avg_completion:.1f} hours")
            else:
                print(f"\nAvg Completion Time: {avg_completion/24:.1f} days")
        print("="*50)

    # ---------------- Feature 13: Export ----------------
    def export_to_txt(self):
        """Export todos to text file"""
        if not self.todos:
            print("\nNo tasks to export.")
            return

        filename = f"todos_export_{datetime.now().strftime('%Y%m%d_%H%M%S')}.txt"

        try:
            with open(filename, 'w', encoding='utf-8') as f:
                f.write("TO-DO LIST EXPORT\n")
                f.write(f"Generated: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n")
                f.write("="*60 + "\n\n")

                # Group by status
                pending = [t for t in self.todos if not t['completed']]
                completed = [t for t in self.todos if t['completed']]

                f.write(f"PENDING ({len(pending)})\n")
                f.write("-" * 60 + "\n")
                for todo in pending:
                    f.write(f"[{todo['id']}] {todo['title']}\n")
                    if todo['description']:
                        f.write(f" {todo['description']}\n")
                    f.write(f" Priority: {todo['priority']}")
                    if todo['due_date']:
                        f.write(f" | Due: {todo['due_date']}")
                    f.write(f" | Created: {todo['created']}\n\n")

                f.write(f"\nCOMPLETED ({len(completed)})\n")
                f.write("-" * 60 + "\n")
                for todo in completed:
                    f.write(f"[{todo['id']}] ✓ {todo['title']}\n")
                    if todo['completed_at']:
                        f.write(f" Completed: {todo['completed_at']}\n")
                    f.write("\n")

            print(f"\nExported to: {filename}")
            print(f"Exported {len(self.todos)} tasks")
        except Exception as e:
            print(f"Error exporting: {e}")

    # ---------------- Feature 14: Clear Completed ----------------
    def clear_completed(self):
        """Delete all completed tasks"""
        completed = [t for t in self.todos if t['completed']]
        if not completed:
            print("\nNo completed tasks to clear.")
            return

        print(f"\nFound {len(completed)} completed tasks.")
        confirm = input("Delete all completed tasks? y/n: ").lower()
        if confirm == 'y':
            self.todos = [t for t in self.todos if not t['completed']]
            self.save_todos()
            print(f"Deleted {len(completed)} completed tasks.")
        else:
            print("Cancelled.")

    def run(self):
        """Main program loop"""
        print("Welcome to To-Do List CLI!")
        print("Track tasks with priorities, due dates, and search.")

        while True:
            self.display_menu()
            choice = input("Choose 1-15: ").strip()

            if choice == "1":
                self.add_task()
            elif choice == "2":
                self.list_tasks()
            elif choice == "3":
                self.complete_task()
            elif choice == "4":
                self.uncomplete_task()
            elif choice == "5":
                self.delete_task()
            elif choice == "6":
                self.edit_task()
            elif choice == "7":
                self.set_priority()
            elif choice == "8":
                self.set_due_date()
            elif choice == "9":
                self.search_tasks()
            elif choice == "10":
                self.sort_tasks()
            elif choice == "11":
                self.show_overdue()
            elif choice == "12":
                self.show_stats()
            elif choice == "13":
                self.export_to_txt()
            elif choice == "14":
                self.clear_completed()
            elif choice == "15":
                print("\nStay productive! Goodbye!")
                break
            else:
                print("Please pick 1-15.")

            input("\nPress Enter to continue...")

if __name__ == "__main__":
    app = TodoList()
    app.run()