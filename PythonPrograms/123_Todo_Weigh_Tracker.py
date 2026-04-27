import tkinter as tk
from tkinter import messagebox, filedialog, ttk
import json
import matplotlib.pyplot as plt
from matplotlib.dates import DateFormatter
import pandas as pd
from datetime import datetime, timedelta
import os

# ---------------- DATA ----------------
PERIODS = {
    "1 Week": 7,
    "2 Weeks": 14,
    "1 Month": 30,
    "Quarter": 90,
    "6 Months": 180,
    "1 Year": 365
}

current_period = "1 Month"
start_date = datetime.today()
AUTOSAVE_FILE = "weight_tracker_autosave.json"
GOAL_WEIGHT = None

def generate_days(num_days, start_dt):
    return [
        {
            "day": i + 1,
            "date": (start_dt + timedelta(days=i)).strftime("%Y-%m-%d"),
            "weight": "",
            "done": False,
            "notes": ""
        }
        for i in range(num_days)
    ]

days_data = generate_days(PERIODS[current_period], start_date)

# ---------------- FUNCTIONS ----------------

def autosave():
    save_obj = {
        "period": current_period,
        "start_date": start_date.strftime("%Y-%m-%d"),
        "goal_weight": GOAL_WEIGHT,
        "data": days_data
    }
    with open(AUTOSAVE_FILE, "w") as f:
        json.dump(save_obj, f, indent=2)

def load_autosave():
    global days_data, current_period, start_date, GOAL_WEIGHT
    if os.path.exists(AUTOSAVE_FILE):
        try:
            with open(AUTOSAVE_FILE, "r") as f:
                loaded = json.load(f)
            days_data = loaded["data"]
            current_period = loaded.get("period", "1 Month")
            start_date = datetime.strptime(loaded.get("start_date"), "%Y-%m-%d")
            GOAL_WEIGHT = loaded.get("goal_weight")
            return True
        except:
            return False
    return False

def update_list():
    listbox.delete(0, tk.END)
    for d in days_data:
        status = "✔" if d["done"] else "✗"
        weight = f"{d['weight']} kg" if d["weight"] else "--"
        note_flag = "*" if d.get("notes") else ""
        listbox.insert(tk.END, f"{d['date']} [{status}] {weight} {note_flag}")

        # Color coding
        idx = len(listbox.get(0, tk.END)) - 1
        today = datetime.today().date()
        entry_date = datetime.strptime(d['date'], "%Y-%m-%d").date()

        if d["weight"]:
            listbox.itemconfig(idx, {'bg': '#1e4620', 'fg': 'white'}) # Green: logged
        elif entry_date < today:
            listbox.itemconfig(idx, {'bg': '#4a3c1a', 'fg': 'white'}) # Yellow: missed
        else:
            listbox.itemconfig(idx, {'bg': '#2a2a2a', 'fg': 'white'}) # Future

    update_progress()
    update_stats()

def flash_entry_error():
    original_bg = weight_entry.cget("bg")
    weight_entry.config(bg="#8b0000")
    root.after(800, lambda: weight_entry.config(bg=original_bg))

def add_weight():
    try:
        index = listbox.curselection()[0]
        weight = weight_entry.get().strip()
        notes = notes_entry.get().strip()

        if not weight:
            status_label.config(text="Enter weight")
            flash_entry_error()
            return

        weight = float(weight)
        if weight <= 0 or weight > 300:
            status_label.config(text="Weight must be 0 to 300 kg")
            flash_entry_error()
            return

        days_data[index]["weight"] = weight
        days_data[index]["done"] = True
        days_data[index]["notes"] = notes

        update_list()
        weight_entry.delete(0, tk.END)
        notes_entry.delete(0, tk.END)
        status_label.config(text=f"{days_data[index]['date']} updated")
        autosave()

    except ValueError:
        status_label.config(text="Numbers only")
        flash_entry_error()
    except IndexError:
        status_label.config(text="Select a day first")

def toggle_day():
    try:
        index = listbox.curselection()[0]
        days_data[index]["done"] = not days_data[index]["done"]
        update_list()
        autosave()
    except IndexError:
        status_label.config(text="Select a day")

def clear_day():
    try:
        index = listbox.curselection()[0]
        days_data[index]["weight"] = ""
        days_data[index]["done"] = False
        days_data[index]["notes"] = ""
        update_list()
        autosave()
    except IndexError:
        status_label.config(text="Select a day")

def copy_yesterday():
    try:
        index = listbox.curselection()[0]
        if index > 0 and days_data[index-1]["weight"]:
            weight_entry.delete(0, tk.END)
            weight_entry.insert(0, str(days_data[index-1]["weight"]))
            status_label.config(text="Copied yesterday's weight")
    except IndexError:
        status_label.config(text="Select a day first")

def update_progress():
    done = sum(1 for d in days_data if d["done"])
    total = len(days_data)
    progress_label.config(text=f"Completed: {done}/{total} days")
    progress_bar['value'] = done / total * 100 if total > 0 else 0

def update_stats():
    weights = [float(d["weight"]) for d in days_data if d["weight"]!= ""]
    if not weights:
        stats_text.set("No data yet")
        return

    start_w = weights[0]
    current_w = weights[-1]
    change = current_w - start_w
    avg_7 = sum(weights[-7:]) / len(weights[-7:]) if len(weights) >= 1 else current_w

    # Best streak calculation
    streak, max_streak = 0, 0
    for d in days_data:
        if d["done"]:
            streak += 1
            max_streak = max(max_streak, streak)
        else:
            streak = 0

    goal_text = ""
    if GOAL_WEIGHT:
        to_goal = GOAL_WEIGHT - current_w
        goal_text = f" | To goal: {to_goal:+.1f} kg"

    stats_text.set(
        f"Start: {start_w:.1f} kg | Current: {current_w:.1f} kg | "
        f"Change: {change:+.1f} kg | 7-day avg: {avg_7:.1f} kg | "
        f"Best streak: {max_streak} days{goal_text}"
    )

def set_goal():
    global GOAL_WEIGHT
    try:
        goal = float(goal_entry.get())
        if goal <= 0 or goal > 300:
            raise ValueError
        GOAL_WEIGHT = goal
        update_stats()
        autosave()
        status_label.config(text=f"Goal set to {goal} kg")
    except ValueError:
        status_label.config(text="Invalid goal weight")

def plot_graph():
    entries = [(d["date"], float(d["weight"])) for d in days_data if d["weight"]!= ""]
    if not entries:
        messagebox.showwarning("No Data", "No weights to plot")
        return

    dates_str, weights = zip(*entries)
    dates = [datetime.strptime(d, "%Y-%m-%d") for d in dates_str]

    plt.style.use('dark_background')
    fig, ax = plt.subplots(figsize=(12, 6))

    # Raw data
    ax.plot(dates, weights, marker='o', markersize=4, alpha=0.4,
            label='Daily', color='#00ff88', linewidth=1)

    # 7-day moving average
    if len(weights) >= 2:
        weights_series = pd.Series(weights)
        avg = weights_series.rolling(window=7, min_periods=1).mean()
        ax.plot(dates, avg, label='7-day avg', color='#ff8800', linewidth=2.5)

    # Goal line
    if GOAL_WEIGHT:
        ax.axhline(y=GOAL_WEIGHT, color='#ff4444', linestyle='--',
                   linewidth=2, label=f'Goal: {GOAL_WEIGHT} kg')

    ax.set_title(f"{period_var.get()} Weight Progress", fontsize=14, pad=15)
    ax.set_xlabel("Date")
    ax.set_ylabel("Weight (kg)")
    ax.grid(True, alpha=0.2)
    ax.legend()
    ax.xaxis.set_major_formatter(DateFormatter('%m-%d'))
    plt.xticks(rotation=45)
    plt.tight_layout()
    plt.show()

def save_data():
    file = filedialog.asksaveasfilename(
        defaultextension=".json",
        initialfile=f"tracker_{current_period.replace(' ', '_')}_{start_date.strftime('%Y%m%d')}.json"
    )
    if not file:
        return

    save_obj = {
        "period": current_period,
        "start_date": start_date.strftime("%Y-%m-%d"),
        "goal_weight": GOAL_WEIGHT,
        "data": days_data
    }
    with open(file, "w") as f:
        json.dump(save_obj, f, indent=2)

    status_label.config(text="Saved successfully")

def export_csv():
    import csv
    file = filedialog.asksaveasfilename(
        defaultextension=".csv",
        initialfile=f"tracker_{current_period.replace(' ', '_')}.csv"
    )
    if not file:
        return

    with open(file, 'w', newline='') as f:
        writer = csv.writer(f)
        writer.writerow(['Date', 'Weight_kg', 'Done', 'Notes'])
        for d in days_data:
            writer.writerow([d['date'], d['weight'], d['done'], d.get('notes', '')])

    status_label.config(text="Exported to CSV")

def load_data():
    global days_data, current_period, start_date, GOAL_WEIGHT
    file = filedialog.askopenfilename(filetypes=[("JSON", "*.json")])
    if not file:
        return

    try:
        with open(file, "r") as f:
            loaded = json.load(f)

        if isinstance(loaded, dict) and "data" in loaded:
            days_data = loaded["data"]
            current_period = loaded.get("period", "1 Month")
            start_date = datetime.strptime(loaded.get("start_date"), "%Y-%m-%d")
            GOAL_WEIGHT = loaded.get("goal_weight")
        else:
            days_data = loaded
            current_period = "Custom"

        period_var.set(current_period)
        if GOAL_WEIGHT:
            goal_entry.delete(0, tk.END)
            goal_entry.insert(0, str(GOAL_WEIGHT))
        update_list()
        status_label.config(text=f"Loaded {current_period}")
        autosave()
    except Exception as e:
        messagebox.showerror("Error", f"Invalid file: {e}")

def change_period(*args):
    global days_data, current_period, start_date

    new_period = period_var.get()
    if new_period == current_period:
        return

    if any(d["weight"] for d in days_data):
        if not messagebox.askyesno("Change Period",
            f"Switching to {new_period} will reset current data. Continue?"):
            period_var.set(current_period)
            return

    current_period = new_period
    start_date = datetime.today()
    days_data = generate_days(PERIODS[current_period], start_date)
    update_list()
    status_label.config(text=f"Started new {current_period} tracker")
    autosave()

def reset_all():
    if messagebox.askyesno("Confirm", f"Reset all {len(days_data)} days?"):
        for d in days_data:
            d["weight"] = ""
            d["done"] = False
            d["notes"] = ""
        update_list()
        autosave()

def on_select(event):
    try:
        index = listbox.curselection()[0]
        weight_entry.delete(0, tk.END)
        notes_entry.delete(0, tk.END)
        if days_data[index]["weight"]:
            weight_entry.insert(0, str(days_data[index]["weight"]))
        if days_data[index].get("notes"):
            notes_entry.insert(0, days_data[index]["notes"])
    except IndexError:
        pass

def exit_app():
    autosave()
    root.destroy()

# ---------------- GUI ----------------

root = tk.Tk()
root.title("Weight Tracker Pro")
root.geometry("700x750")
root.configure(bg="#1a1a1a")

style = ttk.Style()
style.theme_use('clam')
style.configure("TProgressbar", background='#00ff88', troughcolor='#333')

# ---------------- STATS PANEL ----------------
stats_frame = tk.Frame(root, bg="#252525", relief=tk.RAISED, bd=1)
stats_frame.pack(fill=tk.X, padx=10, pady=(10, 5))

stats_text = tk.StringVar(value="No data yet")
tk.Label(stats_frame, textvariable=stats_text, bg="#252525", fg="#00ff88",
         font=("Consolas", 9), pady=8).pack()

progress_bar = ttk.Progressbar(stats_frame, length=400, mode='determinate')
progress_bar.pack(pady=(0, 8))

# ---------------- TOP CONTROLS ----------------
top_frame = tk.Frame(root, bg="#1a1a1a")
top_frame.pack(pady=5, fill=tk.X, padx=10)

tk.Label(top_frame, text="Period:", bg="#1a1a1a", fg="white").grid(row=0, column=0, padx=5)
period_var = tk.StringVar(value=current_period)
period_menu = tk.OptionMenu(top_frame, period_var, *PERIODS.keys(), command=change_period)
period_menu.config(width=10, bg="#333", fg="white")
period_menu.grid(row=0, column=1, padx=5)

tk.Label(top_frame, text="Goal:", bg="#1a1a1a", fg="white").grid(row=0, column=2, padx=5)
goal_entry = tk.Entry(top_frame, width=8, bg="#333", fg="white")
goal_entry.grid(row=0, column=3, padx=5)
tk.Button(top_frame, text="Set", command=set_goal, bg="#444", fg="white").grid(row=0, column=4, padx=5)

# ---------------- INPUT ROW ----------------
input_frame = tk.Frame(root, bg="#1a1a1a")
input_frame.pack(pady=5, fill=tk.X, padx=10)

tk.Label(input_frame, text="Weight (kg):", bg="#1a1a1a", fg="white").grid(row=0, column=0, padx=5)
weight_entry = tk.Entry(input_frame, width=10, bg="#333", fg="white")
weight_entry.grid(row=0, column=1, padx=5)
weight_entry.bind('<Return>', lambda e: add_weight())

tk.Label(input_frame, text="Notes:", bg="#1a1a1a", fg="white").grid(row=0, column=2, padx=5)
notes_entry = tk.Entry(input_frame, width=25, bg="#333", fg="white")
notes_entry.grid(row=0, column=3, padx=5)
notes_entry.bind('<Return>', lambda e: add_weight())

add_btn = tk.Button(input_frame, text="Add/Update", command=add_weight, bg="#0066cc", fg="white")
add_btn.grid(row=0, column=4, padx=5)

copy_btn = tk.Button(input_frame, text="Copy Yesterday", command=copy_yesterday, bg="#444", fg="white")
copy_btn.grid(row=0, column=5, padx=5)

# ---------------- LIST ----------------
frame = tk.Frame(root)
frame.pack(pady=10, fill=tk.BOTH, expand=True, padx=10)

scrollbar = tk.Scrollbar(frame)
scrollbar.pack(side=tk.RIGHT, fill=tk.Y)

listbox = tk.Listbox(frame, font=("Consolas", 10), yscrollcommand=scrollbar.set,
                     bg="#2a2a2a", fg="white", selectbackground="#0066cc")
listbox.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
listbox.bind('<<ListboxSelect>>', on_select)

scrollbar.config(command=listbox.yview)

# ---------------- BUTTONS ----------------
btn_frame = tk.Frame(root, bg="#1a1a1a")
btn_frame.pack(pady=5)

tk.Button(btn_frame, text="Toggle Done", width=12, command=toggle_day,
          bg="#444", fg="white").grid(row=0, column=0, padx=3)
tk.Button(btn_frame, text="Clear Day", width=12, command=clear_day,
          bg="#444", fg="white").grid(row=0, column=1, padx=3)
tk.Button(btn_frame, text="Plot Graph", width=12, command=plot_graph,
          bg="#0066cc", fg="white").grid(row=0, column=2, padx=3)

# ---------------- FILE ----------------
file_frame = tk.Frame(root, bg="#1a1a1a")
file_frame.pack(pady=5)

tk.Button(file_frame, text="Save JSON", width=12, command=save_data,
          bg="#444", fg="white").grid(row=0, column=0, padx=3)
tk.Button(file_frame, text="Export CSV", width=12, command=export_csv,
          bg="#444", fg="white").grid(row=0, column=1, padx=3)
tk.Button(file_frame, text="Load", width=12, command=load_data,
          bg="#444", fg="white").grid(row=0, column=2, padx=3)
tk.Button(file_frame, text="Reset", width=12, command=reset_all,
          bg="#cc0000", fg="white").grid(row=0, column=3, padx=3)
tk.Button(file_frame, text="Exit", width=12, command=exit_app,
          bg="#444", fg="white").grid(row=0, column=4, padx=3)

# ---------------- STATUS ----------------
progress_label = tk.Label(root, text="Completed: 0/30 days", bg="#1a1a1a", fg="lightgreen")
progress_label.pack()

status_label = tk.Label(root, text="Ready", bg="#1a1a1a", fg="white")
status_label.pack(fill=tk.X, pady=5)

# ---------------- KEYBOARD SHORTCUTS ----------------
root.bind('<Delete>', lambda e: clear_day())
root.bind('<Control-s>', lambda e: save_data())
root.bind('<Control-e>', lambda e: export_csv())

# ---------------- RUN ----------------
if load_autosave():
    period_var.set(current_period)
    if GOAL_WEIGHT:
        goal_entry.insert(0, str(GOAL_WEIGHT))
    status_label.config(text="Autosave loaded")

update_list()
root.mainloop()