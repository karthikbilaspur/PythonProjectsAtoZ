"""
Day 7 Program 10: __lt__ for Sorting Custom Objects
Explanation: __lt__ defines <. When we call sorted(), Python uses < to compare items.
By implementing __lt__ to compare file sizes, we can sort File objects directly.
Without __lt__, sorted(files) would crash because Python doesn't know how to compare Files.
"""

class File:
    def __init__(self, name, bytes):
        self.name = name
        self.bytes = bytes

    def __lt__(self, other):
        # Called when we do file1 < file2
        # Compare by size in bytes
        return self.bytes < other.bytes

    def __repr__(self):
        return f"File('{self.name}', {self.bytes}B)"

if __name__ == "__main__":
    files = [
        File("video.mp4", 50000000),
        File("doc.txt", 1200),
        File("image.png", 340000)
    ]
    # sorted() uses __lt__ to order them smallest to largest
    for f in sorted(files):
        print(f)