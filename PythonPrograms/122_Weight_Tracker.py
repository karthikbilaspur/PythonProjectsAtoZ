import tkinter as tk
from tkinter import messagebox, filedialog
import json
from datetime import datetime
import matplotlib.pyplot as plt

# ---------------- GLOBAL DATA ----------------
data = []

# ---------------- FUNCTIONS ----------------

def add_entry():
    date = date_entry.get().strip()
    weight = weight_entry.get().strip()

    if not date or not weight:
        status_label.config(text="Fill all fields")
        return

    try:
        weight = float(weight)
        datetime.strptime(date, "%Y-%m-%d")
    except:
        status_label.config(text="Invalid input (YYYY-MM-DD, number)")
        return

    data.append({"date": date, "weight": weight})
    update_list()
    clear_fields()
    status_label.config(text="Entry added")


def update_list():
    listbox.delete(0, tk.END)
    for entry in data:
        listbox.insert(tk.END, f"{entry['date']} - {entry['weight']} kg")
    update_stats()


def delete_entry():
    try:
        index = listbox.curselection()[0]
        data.pop(index)
        update_list()
        status_label.config(text="Entry deleted")
    except:
        status_label.config(text="Select an entry first")


def clear_fields():
    date_entry.delete(0, tk.END)
    weight_entry.delete(0, tk.END)


def save_data():
    file = filedialog.asksaveasfilename(defaultextension=".json")
    if not file:
        return

    with open(file, "w") as f:
        json.dump(data, f)

    status_label.config(text="Data saved")


def load_data():
    global data
    file = filedialog.askopenfilename(filetypes=[("JSON files", "*.json")])
    if not file:
        return

    try:
        with open(file, "r") as f:
            data = json.load(f)
        update_list()
        status_label.config(text="Data loaded")
    except:
        messagebox.showerror("Error", "Invalid file")


def plot_graph():
    if not data:
        messagebox.showwarning("Warning", "No data to plot")
        return

    # Sort by date
    sorted_data = sorted(data, key=lambda x: x["date"])
    dates = [d["date"] for d in sorted_data]
    weights = [d["weight"] for d in sorted_data]

    plt.figure()
    plt.plot(dates, weights, marker='o')
    plt.title("Weight Progress")
    plt.xlabel("Date")
    plt.ylabel("Weight (kg)")
    plt.xticks(rotation=45)
    plt.tight_layout()
    plt.show()


def update_stats():
    if not data:
        stats_label.config(text="No data")
        return

    weights = [d["weight"] for d in data]
    latest = weights[-1]
    minimum = min(weights)
    maximum = max(weights)

    stats_label.config(
        text=f"Latest: {latest} kg | Min: {minimum} kg | Max: {maximum} kg"
    )


def exit_app():
    root.destroy()


# ---------------- GUI SETUP ----------------

root = tk.Tk()
root.title("Weight Tracker")
root.geometry("500x550")
root.configure(bg="#222")

# ---------------- INPUT ----------------

input_frame = tk.Frame(root, bg="#222")
input_frame.pack(pady=10)

tk.Label(input_frame, text="Date (YYYY-MM-DD)", bg="#222", fg="white").grid(row=0, column=0)
date_entry = tk.Entry(input_frame)
date_entry.grid(row=0, column=1, padx=5)

tk.Label(input_frame, text="Weight (kg)", bg="#222", fg="white").grid(row=1, column=0)
weight_entry = tk.Entry(input_frame)
weight_entry.grid(row=1, column=1, padx=5)

add_btn = tk.Button(input_frame, text="Add Entry", command=add_entry)
add_btn.grid(row=2, column=0, columnspan=2, pady=5)

# ---------------- LIST ----------------

frame = tk.Frame(root)
frame.pack(pady=10, fill=tk.BOTH, expand=True)

scrollbar = tk.Scrollbar(frame)
scrollbar.pack(side=tk.RIGHT, fill=tk.Y)

listbox = tk.Listbox(frame, yscrollcommand=scrollbar.set)
listbox.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)

scrollbar.config(command=listbox.yview)

# ---------------- BUTTONS ----------------

btn_frame = tk.Frame(root, bg="#222")
btn_frame.pack(pady=10)

delete_btn = tk.Button(btn_frame, text="Delete", width=12, command=delete_entry)
delete_btn.grid(row=0, column=0, padx=5)

plot_btn = tk.Button(btn_frame, text="Plot Graph", width=12, command=plot_graph)
plot_btn.grid(row=0, column=1, padx=5)

save_btn = tk.Button(btn_frame, text="Save", width=12, command=save_data)
save_btn.grid(row=0, column=2, padx=5)

load_btn = tk.Button(btn_frame, text="Load", width=12, command=load_data)
load_btn.grid(row=0, column=3, padx=5)

exit_btn = tk.Button(btn_frame, text="Exit", width=12, command=exit_app)
exit_btn.grid(row=0, column=4, padx=5)

# ---------------- STATUS ----------------

status_label = tk.Label(root, text="Ready", bg="#222", fg="white")
status_label.pack(fill=tk.X)

stats_label = tk.Label(root, text="No data", bg="#222", fg="lightgreen")
stats_label.pack()

# ---------------- RUN ----------------

update_list()
root.mainloop()