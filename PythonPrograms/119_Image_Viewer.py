import tkinter as tk
from tkinter import filedialog, messagebox
from PIL import Image, ImageTk
import os

# ---------------- GLOBAL VARIABLES ----------------
image_list = []
current_index = 0


# ---------------- FUNCTIONS ----------------

# Load images from folder
def load_folder():
    global image_list, current_index

    folder = filedialog.askdirectory()
    if not folder:
        return

    valid_ext = ('.png', '.jpg', '.jpeg', '.gif')

    image_list = [
        os.path.join(folder, file)
        for file in os.listdir(folder)
        if file.lower().endswith(valid_ext)
    ]

    if not image_list:
        messagebox.showerror("Error", "No images found in folder")
        return

    current_index = 0
    show_image()


# Display image
def show_image():
    global current_index

    if not image_list:
        return

    img_path = image_list[current_index]

    try:
        img = Image.open(img_path)

        # Resize image to fit window
        img = img.resize((500, 350))
        img_tk = ImageTk.PhotoImage(img)

        image_label.config(image=img_tk)
        image_label.image = img_tk

        # Update status
        status_label.config(
            text=f"Image {current_index + 1} of {len(image_list)}"
        )

        filename_label.config(
            text=os.path.basename(img_path)
        )

    except Exception as e:
        messagebox.showerror("Error", str(e))


# Next image
def next_image(event=None):
    global current_index

    if image_list:
        current_index = (current_index + 1) % len(image_list)
        show_image()


# Previous image
def prev_image(event=None):
    global current_index

    if image_list:
        current_index = (current_index - 1) % len(image_list)
        show_image()


# Exit app
def exit_app():
    root.destroy()


# ---------------- GUI SETUP ----------------

root = tk.Tk()
root.title("Image Viewer")
root.geometry("600x500")
root.resizable(False, False)


# ---------------- IMAGE DISPLAY ----------------

image_label = tk.Label(root)
image_label.pack(pady=10)


# Filename label
filename_label = tk.Label(root, text="", font=("Arial", 10))
filename_label.pack()


# ---------------- BUTTONS ----------------

button_frame = tk.Frame(root)
button_frame.pack(pady=10)

load_btn = tk.Button(
    button_frame,
    text="Load Folder",
    width=12,
    command=load_folder
)
load_btn.grid(row=0, column=0, padx=5)

prev_btn = tk.Button(
    button_frame,
    text="<< Previous",
    width=12,
    command=prev_image
)
prev_btn.grid(row=0, column=1, padx=5)

next_btn = tk.Button(
    button_frame,
    text="Next >>",
    width=12,
    command=next_image
)
next_btn.grid(row=0, column=2, padx=5)

exit_btn = tk.Button(
    button_frame,
    text="Exit",
    width=12,
    command=exit_app
)
exit_btn.grid(row=0, column=3, padx=5)


# ---------------- STATUS ----------------

status_label = tk.Label(
    root,
    text="No folder loaded",
    bd=1,
    relief=tk.SUNKEN,
    anchor=tk.E
)
status_label.pack(side=tk.BOTTOM, fill=tk.X)


# ---------------- KEY BINDINGS ----------------

root.bind("<Right>", next_image)
root.bind("<Left>", prev_image)


# Run app
root.mainloop()