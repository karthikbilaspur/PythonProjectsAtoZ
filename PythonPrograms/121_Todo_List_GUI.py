import tkinter as tk
from tkinter import messagebox, filedialog
import json

# ---------------- GLOBAL VARIABLES ----------------
tasks = []

# ---------------- FUNCTIONS ----------------

def update_listbox():
    listbox.delete(0, tk.END)
    for task in tasks:
        display = f"✔ {task['text']}" if task["done"] else f"✗ {task['text']}"
        listbox.insert(tk.END, display)
    update_status()


def add_task(event=None):
    text = entry.get().strip()
    if text == "":
        status_label.config(text="Task cannot be empty", fg="red")
        return

    tasks.append({"text": text, "done": False})
    entry.delete(0, tk.END)
    update_listbox()
    status_label.config(text="Task added", fg="green")


def toggle_task(event=None):
    try:
        index = listbox.curselection()[0]
        tasks[index]["done"] = not tasks[index]["done"]
        update_listbox()
        status_label.config(text="Task updated", fg="blue")
    except:
        status_label.config(text="No task selected", fg="red")


def delete_task():
    try:
        index = listbox.curselection()[0]
        tasks.pop(index)
        update_listbox()
        status_label.config(text="Task deleted", fg="orange")
    except:
        status_label.config(text="Select a task first", fg="red")


def clear_tasks():
    if messagebox.askyesno("Confirm", "Clear all tasks?"):
        tasks.clear()
        update_listbox()
        status_label.config(text="All tasks cleared", fg="orange")


def save_tasks():
    file = filedialog.asksaveasfilename(defaultextension=".json")
    if not file:
        return
    with open(file, "w") as f:
        json.dump(tasks, f)
    status_label.config(text="Tasks saved", fg="green")


def load_tasks():
    global tasks
    file = filedialog.askopenfilename(filetypes=[("JSON files", "*.json")])
    if not file:
        return
    try:
        with open(file, "r") as f:
            tasks = json.load(f)
        update_listbox()
        status_label.config(text="Tasks loaded", fg="green")
    except:
        messagebox.showerror("Error", "Invalid file")


def update_status():
    total = len(tasks)
    done = sum(1 for t in tasks if t["done"])
    counter_label.config(text=f"Total: {total} | Completed: {done}")


def exit_app():
    root.destroy()


# ---------------- GUI SETUP ----------------

root = tk.Tk()
root.title("Advanced To-Do List")
root.geometry("500x500")
root.configure(bg="#222")

# ---------------- INPUT ----------------

entry = tk.Entry(root, font=("Arial", 14))
entry.pack(pady=10, fill=tk.X, padx=10)
entry.bind("<Return>", add_task)

# ---------------- LISTBOX + SCROLL ----------------

frame = tk.Frame(root)
frame.pack(pady=10, fill=tk.BOTH, expand=True)

scrollbar = tk.Scrollbar(frame)
scrollbar.pack(side=tk.RIGHT, fill=tk.Y)

listbox = tk.Listbox(
    frame,
    font=("Arial", 12),
    selectbackground="gray",
    yscrollcommand=scrollbar.set
)
listbox.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)

scrollbar.config(command=listbox.yview)

listbox.bind("<Double-Button-1>", toggle_task)

# ---------------- BUTTONS ----------------

btn_frame = tk.Frame(root, bg="#222")
btn_frame.pack(pady=10)

add_btn = tk.Button(btn_frame, text="Add Task", width=12, command=add_task)
add_btn.grid(row=0, column=0, padx=5)

toggle_btn = tk.Button(btn_frame, text="Toggle Done", width=12, command=toggle_task)
toggle_btn.grid(row=0, column=1, padx=5)

delete_btn = tk.Button(btn_frame, text="Delete", width=12, command=delete_task)
delete_btn.grid(row=0, column=2, padx=5)

clear_btn = tk.Button(btn_frame, text="Clear All", width=12, command=clear_tasks)
clear_btn.grid(row=0, column=3, padx=5)

# ---------------- SAVE/LOAD ----------------

file_frame = tk.Frame(root, bg="#222")
file_frame.pack(pady=5)

save_btn = tk.Button(file_frame, text="Save", width=12, command=save_tasks)
save_btn.grid(row=0, column=0, padx=5)

load_btn = tk.Button(file_frame, text="Load", width=12, command=load_tasks)
load_btn.grid(row=0, column=1, padx=5)

exit_btn = tk.Button(file_frame, text="Exit", width=12, command=exit_app)
exit_btn.grid(row=0, column=2, padx=5)

# ---------------- STATUS ----------------

status_label = tk.Label(
    root,
    text="Welcome!",
    bg="#222",
    fg="white",
    anchor=tk.W
)
status_label.pack(fill=tk.X, side=tk.BOTTOM)

counter_label = tk.Label(
    root,
    text="Total: 0 | Completed: 0",
    bg="#222",
    fg="lightgreen"
)
counter_label.pack()

# ---------------- KEY BINDINGS ----------------

root.bind("<Delete>", lambda e: delete_task())
root.bind("<space>", lambda e: toggle_task())

# ---------------- RUN ----------------

update_listbox()
root.mainloop()