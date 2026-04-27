import tkinter as tk
from tkinter import colorchooser, filedialog
from PIL import ImageGrab

# ---------------- GLOBAL VARIABLES ----------------
brush_color = "black"
brush_size = 5
eraser_on = False


# ---------------- FUNCTIONS ----------------

# Start drawing
def start_draw(event):
    global last_x, last_y
    last_x, last_y = event.x, event.y


# Draw on canvas
def draw(event):
    global last_x, last_y

    color = "white" if eraser_on else brush_color

    canvas.create_line(
        last_x, last_y, event.x, event.y,
        fill=color,
        width=brush_size,
        capstyle=tk.ROUND,
        smooth=True
    )

    last_x, last_y = event.x, event.y


# Choose color
def choose_color():
    global brush_color, eraser_on
    eraser_on = False
    color = colorchooser.askcolor()[1]
    if color:
        brush_color = color
        status_label.config(text=f"Color: {brush_color}")


# Change brush size
def change_size(size):
    global brush_size
    brush_size = int(size)
    status_label.config(text=f"Brush Size: {brush_size}")


# Toggle eraser
def use_eraser():
    global eraser_on
    eraser_on = True
    status_label.config(text="Eraser Mode")


# Clear canvas
def clear_canvas():
    canvas.delete("all")
    status_label.config(text="Canvas Cleared")


# Save drawing
def save_image():
    file_path = filedialog.asksaveasfilename(
        defaultextension=".png",
        filetypes=[("PNG file", "*.png")]
    )
    if not file_path:
        return

    # Get canvas position
    x = root.winfo_rootx() + canvas.winfo_x()
    y = root.winfo_rooty() + canvas.winfo_y()
    x1 = x + canvas.winfo_width()
    y1 = y + canvas.winfo_height()

    ImageGrab.grab().crop((x, y, x1, y1)).save(file_path)
    status_label.config(text="Image Saved")


# Exit app
def exit_app():
    root.destroy()


# ---------------- GUI SETUP ----------------

root = tk.Tk()
root.title("Simple Paint App")
root.geometry("800x600")
root.configure(bg="lightgray")


# ---------------- CANVAS ----------------

canvas = tk.Canvas(root, bg="white", width=700, height=450)
canvas.pack(pady=10)

canvas.bind("<Button-1>", start_draw)
canvas.bind("<B1-Motion>", draw)


# ---------------- TOOLBAR ----------------

toolbar = tk.Frame(root, bg="lightgray")
toolbar.pack()


color_btn = tk.Button(toolbar, text="Color", command=choose_color)
color_btn.grid(row=0, column=0, padx=5)

eraser_btn = tk.Button(toolbar, text="Eraser", command=use_eraser)
eraser_btn.grid(row=0, column=1, padx=5)

clear_btn = tk.Button(toolbar, text="Clear", command=clear_canvas)
clear_btn.grid(row=0, column=2, padx=5)

save_btn = tk.Button(toolbar, text="Save", command=save_image)
save_btn.grid(row=0, column=3, padx=5)

exit_btn = tk.Button(toolbar, text="Exit", command=exit_app)
exit_btn.grid(row=0, column=4, padx=5)


# ---------------- BRUSH SIZE ----------------

size_scale = tk.Scale(
    root,
    from_=1,
    to=20,
    orient=tk.HORIZONTAL,
    label="Brush Size",
    command=change_size
)
size_scale.set(5)
size_scale.pack()


# ---------------- STATUS ----------------

status_label = tk.Label(
    root,
    text="Ready",
    bd=1,
    relief=tk.SUNKEN,
    anchor=tk.W
)
status_label.pack(side=tk.BOTTOM, fill=tk.X)


# Run app
root.mainloop()