"""
Day 7 Program 4: __str__ vs __repr__
Explanation: __str__ is for end users. Called by print() and str(). Should be readable.
__repr__ is for developers. Called in interpreter, lists, or repr(). Should be unambiguous,
ideally valid Python to recreate the object. If __str__ missing, Python falls back to __repr__.
"""

class Card:
    def __init__(self, rank, suit):
        self.rank = rank
        self.suit = suit

    def __str__(self):
        # User-friendly: Ace of Spades
        return f"{self.rank} of {self.suit}"

    def __repr__(self):
        # Developer-friendly: Card('Ace', 'Spades')
        # Good practice: __repr__ should show how to recreate object
        return f"Card('{self.rank}', '{self.suit}')"

if __name__ == "__main__":
    c = Card("Ace", "Spades")
    print(c) # Calls __str__ -> Ace of Spades
    print(repr(c)) # Calls __repr__ -> Card('Ace', 'Spades')
    print([c]) # Lists use __repr__ -> [Card('Ace', 'Spades')]