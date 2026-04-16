#Simple data container class. All **init** does is assign attributes. Methods can format and present that data nicely. Good intro to "data classes".#


class Book:
    def __init__(self, title, author, pages):
        self.title = title
        self.author = author
        self.pages = pages

    def summary(self):
        # Method returns formatted string using all attributes
        return f"'{self.title}' by {self.author}, {self.pages} pages"

if __name__ == "__main__":
    b = Book("Atomic Habits", "James Clear", 320)
    print(b.summary())

