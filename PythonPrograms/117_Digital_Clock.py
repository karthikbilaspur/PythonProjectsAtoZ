import tkinter as tk
from time import strftime

# Global states
is_24_hour = True
running = True
dark_mode = True

# Function to update time
def update_time():
    global running
    if running:
        if is_24_hour:
            time_format = '%H:%M:%S'
        else:
            time_format = '%I:%M:%S %p'

        time_string = strftime(time_format)
        date_string = strftime('%A, %d %B %Y')

        time_label.config(text=time_string)
        date_label.config(text=date_string)

    root.after(1000, update_time)


# Toggle 12/24 hour format
def toggle_format():
    global is_24_hour
    is_24_hour = not is_24_hour


# Start/Stop clock
def toggle_clock():
    global running
    running = not running
    if running:
        status_label.config(text="Running")
    else:
        status_label.config(text="Stopped")


# Toggle theme
def toggle_theme():
    global dark_mode

    if dark_mode:
        root.configure(bg="white")
        time_label.config(bg="white", fg="black")
        date_label.config(bg="white", fg="black")
        status_label.config(bg="white", fg="green")
        frame.config(bg="white")
        dark_mode = False
    else:
        root.configure(bg="black")
        time_label.config(bg="black", fg="cyan")
        date_label.config(bg="black", fg="white")
        status_label.config(bg="black", fg="lightgreen")
        frame.config(bg="black")
        dark_mode = True


# Exit function
def exit_app():
    root.destroy()


# Create main window
root = tk.Tk()
root.title("Advanced Digital Clock")
root.geometry("450x300")
root.resizable(False, False)
root.configure(bg="black")


# Frame for layout
frame = tk.Frame(root, bg="black")
frame.pack(expand=True)


# Time Label
time_label = tk.Label(
    frame,
    font=('Arial', 40, 'bold'),
    bg='black',
    fg='cyan'
)
time_label.pack(pady=10)


# Date Label
date_label = tk.Label(
    frame,
    font=('Arial', 16),
    bg='black',
    fg='white'
)
date_label.pack()


# Status Label
status_label = tk.Label(
    frame,
    font=('Arial', 12),
    text="Running",
    bg='black',
    fg='lightgreen'
)
status_label.pack(pady=5)


# Buttons Frame
button_frame = tk.Frame(frame, bg="black")
button_frame.pack(pady=10)


# Buttons
format_btn = tk.Button(
    button_frame,
    text="Toggle 12/24",
    command=toggle_format,
    width=12
)
format_btn.grid(row=0, column=0, padx=5)

start_stop_btn = tk.Button(
    button_frame,
    text="Start/Stop",
    command=toggle_clock,
    width=12
)
start_stop_btn.grid(row=0, column=1, padx=5)

theme_btn = tk.Button(
    button_frame,
    text="Dark/Light",
    command=toggle_theme,
    width=12
)
theme_btn.grid(row=0, column=2, padx=5)

exit_btn = tk.Button(
    button_frame,
    text="Exit",
    command=exit_app,
    width=12
)
exit_btn.grid(row=0, column=3, padx=5)


# Footer Label
footer = tk.Label(
    root,
    text="Tkinter Digital Clock",
    font=('Arial', 10),
    bg="black",
    fg="gray"
)
footer.pack(side="bottom", pady=5)


# Start updating time
update_time()

# Run app
root.mainloop()