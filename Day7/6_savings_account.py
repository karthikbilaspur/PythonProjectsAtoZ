"""
Day 7 Program 6: Inheritance + Overriding with Extra Rules
Explanation: SavingsAccount is a BankAccount with extra rules. We inherit deposit/withdraw
from BankAccount using super(), but add interest_rate and min_balance. withdraw() is overridden
to check min_balance before allowing withdrawal. super().withdraw() reuses parent logic.
"""

class BankAccount:
    def __init__(self, balance):
        self.balance = balance
    def withdraw(self, amount):
        if amount <= self.balance:
            self.balance -= amount
            return True
        return False

class SavingsAccount(BankAccount): # Inherits balance and withdraw
    def __init__(self, balance, interest_rate, min_balance=500):
        super().__init__(balance) # Set balance using parent __init__
        self.interest_rate = interest_rate
        self.min_balance = min_balance # New rule for savings

    def withdraw(self, amount):
        # Check savings-specific rule first
        if self.balance - amount < self.min_balance:
            print("Cannot go below minimum balance")
            return False
        # If rule passes, use parent's withdraw logic
        return super().withdraw(amount)

if __name__ == "__main__":
    s = SavingsAccount(1000, 0.04)
    print(s.withdraw(400)) # True, balance becomes 600
    print(s.withdraw(200)) # False, would go below 500