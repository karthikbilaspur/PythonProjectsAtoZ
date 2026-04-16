# This program shows *args for variable positional args and **kwargs for keywords
def show_info(*args, **kwargs):
    print("Args:", args) # tuple of extra positional arguments
    print("Kwargs:", kwargs) # dict of keyword arguments

show_info(1, 2, 3, name="Bob", age=30)