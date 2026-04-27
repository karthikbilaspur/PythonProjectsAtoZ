import tkinter as tk
import math

# Function to update expression
def press(key):
    global expression
    expression += str(key)
    equation.set(expression)

# Function to evaluate expression
def equalpress():
    global expression
    try:
        # Replace math functions for eval
        result = str(eval(expression))
        equation.set(result)
        expression = result
    except:
        equation.set("Error")
        expression = ""

# Clear screen
def clear():
    global expression
    expression = ""
    equation.set("")

# Scientific functions
def apply_func(func):
    global expression
    try:
        value = eval(expression)
        result = func(value)
        equation.set(str(result))
        expression = str(result)
    except:
        equation.set("Error")
        expression = ""

# GUI setup
root = tk.Tk()
root.title("Advanced Calculator")
root.geometry("350x500")

expression = ""
equation = tk.StringVar()

entry = tk.Entry(root, textvariable=equation, font=('Arial', 20), bd=10, insertwidth=2, width=14, borderwidth=4)
entry.grid(row=0, column=0, columnspan=4)

# Button layout
buttons = [
    ('7',1,0), ('8',1,1), ('9',1,2), ('/',1,3),
    ('4',2,0), ('5',2,1), ('6',2,2), ('*',2,3),
    ('1',3,0), ('2',3,1), ('3',3,2), ('-',3,3),
    ('0',4,0), ('.',4,1), ('=',4,2), ('+',4,3),
]

for (text, row, col) in buttons:
    if text == "=":
        tk.Button(root, text=text, padx=20, pady=20,
                  command=equalpress).grid(row=row, column=col)
    else:
        tk.Button(root, text=text, padx=20, pady=20,
                  command=lambda t=text: press(t)).grid(row=row, column=col)

# Advanced buttons
tk.Button(root, text="C", padx=20, pady=20, command=clear).grid(row=5, column=0)
tk.Button(root, text="√", padx=20, pady=20, command=lambda: apply_func(math.sqrt)).grid(row=5, column=1)
tk.Button(root, text="sin", padx=20, pady=20, command=lambda: apply_func(math.sin)).grid(row=5, column=2)
tk.Button(root, text="cos", padx=20, pady=20, command=lambda: apply_func(math.cos)).grid(row=5, column=3)

tk.Button(root, text="tan", padx=20, pady=20, command=lambda: apply_func(math.tan)).grid(row=6, column=0)
tk.Button(root, text="log", padx=20, pady=20, command=lambda: apply_func(math.log10)).grid(row=6, column=1)
tk.Button(root, text="π", padx=20, pady=20, command=lambda: press(math.pi)).grid(row=6, column=2)
tk.Button(root, text="e", padx=20, pady=20, command=lambda: press(math.e)).grid(row=6, column=3)

tk.Button(root, text="x²", padx=20, pady=20, command=lambda: press("**2")).grid(row=7, column=0)
tk.Button(root, text="xʸ", padx=20, pady=20, command=lambda: press("**")).grid(row=7, column=1)

root.mainloop()