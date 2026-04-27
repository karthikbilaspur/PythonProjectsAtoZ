import tkinter as tk
from tkinter import messagebox

# ---------------- GLOBAL VARIABLES ----------------
dark_mode = True

# Dummy credentials (for demo)
VALID_USERNAME = "admin"
VALID_PASSWORD = "1234"


# ---------------- FUNCTIONS ----------------

# Login validation
def login():
    username = username_entry.get()
    password = password_entry.get()

    if username == "" or password == "":
        status_label.config(text="Please fill all fields", fg="red")
    elif username == VALID_USERNAME and password == VALID_PASSWORD:
        status_label.config(text="Login Successful", fg="green")
        messagebox.showinfo("Success", "Welcome " + username)
    else:
        status_label.config(text="Invalid Username or Password", fg="red")


# Clear input fields
def clear_fields():
    username_entry.delete(0, tk.END)
    password_entry.delete(0, tk.END)
    status_label.config(text="")


# Toggle password visibility
def toggle_password():
    if password_entry.cget('show') == '*':
        password_entry.config(show='')
        show_btn.config(text="Hide")
    else:
        password_entry.config(show='*')
        show_btn.config(text="Show")


# Toggle theme
def toggle_theme():
    global dark_mode

    if dark_mode:
        root.configure(bg="white")
        frame.config(bg="white")
        title_label.config(bg="white", fg="black")
        username_label.config(bg="white", fg="black")
        password_label.config(bg="white", fg="black")
        status_label.config(bg="white")
        dark_mode = False
    else:
        root.configure(bg="black")
        frame.config(bg="black")
        title_label.config(bg="black", fg="cyan")
        username_label.config(bg="black", fg="white")
        password_label.config(bg="black", fg="white")
        status_label.config(bg="black")
        dark_mode = True


# Exit app
def exit_app():
    root.destroy()


# ---------------- GUI SETUP ----------------

root = tk.Tk()
root.title("Advanced Login Form")
root.geometry("400x350")
root.resizable(False, False)
root.configure(bg="black")

frame = tk.Frame(root, bg="black")
frame.pack(expand=True)


# ---------------- TITLE ----------------

title_label = tk.Label(
    frame,
    text="Login System",
    font=("Arial", 20, "bold"),
    bg="black",
    fg="cyan"
)
title_label.pack(pady=10)


# ---------------- USERNAME ----------------

username_label = tk.Label(
    frame,
    text="Username",
    font=("Arial", 12),
    bg="black",
    fg="white"
)
username_label.pack()

username_entry = tk.Entry(frame, font=("Arial", 12))
username_entry.pack(pady=5)


# ---------------- PASSWORD ----------------

password_label = tk.Label(
    frame,
    text="Password",
    font=("Arial", 12),
    bg="black",
    fg="white"
)
password_label.pack()

password_entry = tk.Entry(frame, font=("Arial", 12), show="*")
password_entry.pack(pady=5)


# Show/Hide Button
show_btn = tk.Button(
    frame,
    text="Show",
    command=toggle_password,
    width=8
)
show_btn.pack(pady=5)


# ---------------- REMEMBER ME ----------------

remember_var = tk.IntVar()
remember_check = tk.Checkbutton(
    frame,
    text="Remember Me",
    variable=remember_var,
    bg="black",
    fg="white",
    selectcolor="black"
)
remember_check.pack()


# ---------------- STATUS ----------------

status_label = tk.Label(
    frame,
    text="",
    font=("Arial", 10),
    bg="black",
    fg="red"
)
status_label.pack(pady=5)


# ---------------- BUTTONS ----------------

button_frame = tk.Frame(frame, bg="black")
button_frame.pack(pady=10)

login_btn = tk.Button(
    button_frame,
    text="Login",
    width=10,
    command=login
)
login_btn.grid(row=0, column=0, padx=5)

clear_btn = tk.Button(
    button_frame,
    text="Clear",
    width=10,
    command=clear_fields
)
clear_btn.grid(row=0, column=1, padx=5)

theme_btn = tk.Button(
    button_frame,
    text="Theme",
    width=10,
    command=toggle_theme
)
theme_btn.grid(row=0, column=2, padx=5)

exit_btn = tk.Button(
    button_frame,
    text="Exit",
    width=10,
    command=exit_app
)
exit_btn.grid(row=0, column=3, padx=5)


# ---------------- FOOTER ----------------

footer = tk.Label(
    root,
    text="Tkinter Login GUI",
    font=("Arial", 9),
    bg="black",
    fg="gray"
)
footer.pack(side="bottom", pady=5)


# Run app
root.mainloop()