"""
Day 7 Program 7: __eq__ for Custom Equality
Explanation: By default, objects compare by memory address. __eq__ lets us define when two
objects should be considered equal. Here two Songs are equal if title and artist match,
even if they are different objects in memory. This makes == work intuitively.
"""

class Song:
    def __init__(self, title, artist):
        self.title = title
        self.artist = artist

    def __eq__(self, other):
        # Called when we do song1 == song2
        # Check if other is a Song and compare key attributes
        if isinstance(other, Song):
            return self.title == other.title and self.artist == other.artist
        return False

if __name__ == "__main__":
    s1 = Song("Kesariya", "Arijit")
    s2 = Song("Kesariya", "Arijit") # Different object, same data
    s3 = Song("Kesariya", "Pritam")
    print(s1 == s2) # True because __eq__ says title+artist match
    print(s1 == s3) # False, artist differs
    print(s1 is s2) # False, they are different objects in memory