"""
Day 8 Program 6: Read-Only Property
Explanation: @property without setter makes balance read-only. _balance can only change
via deposit/withdraw methods. Direct assignment acc.balance = 9999 fails because no setter.
This enforces that all balance changes go through our methods which might log or validate.
"""
class BankAccount:
    def __init__(self, owner, balance):
        self.owner = owner
        self._balance = balance # Private storage

    @property
    def balance(self):
        # Getter only, no setter = read-only from outside
        return self._balance

    def deposit(self, amount):
        if amount > 0:
            self._balance += amount # Only we can modify _balance

    def withdraw(self, amount):
        if 0 < amount <= self._balance:
            self._balance -= amount

if __name__ == "__main__":
    acc = BankAccount("Riya", 1000)
    print(acc.balance) # Works: 1000
    acc.deposit(500)
    print(acc.balance) # Works: 1500
    # acc.balance = 9999 # Uncomment: AttributeError, no setter