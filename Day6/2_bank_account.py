class BankAccount:
    def __init__(self, owner, balance=0):
        self.owner = owner
        self.balance = balance  # default balance is 0 if not given

    def deposit(self, amount):
        if amount > 0:
            self.balance += amount  # modify instance attribute
            return f"Deposited {amount}. New balance: {self.balance}"
        return "Deposit must be positive."

    def withdraw(self, amount):
        if amount > self.balance:
            return "Insufficient funds."  # business logic inside method
        self.balance -= amount
        return f"Withdrew {amount}. New balance: {self.balance}"

    def get_balance(self):
        return self.balance

if __name__ == "__main__":
    acc = BankAccount("Rahul", 1000)
    print(acc.deposit(500))
    print(acc.withdraw(200))
    print(acc.get_balance())