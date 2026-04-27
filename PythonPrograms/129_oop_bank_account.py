from datetime import datetime
from abc import ABC, abstractmethod

class InsufficientFundsError(Exception):
    """Custom exception for withdrawal/debit errors"""
    pass

class BankAccount(ABC):
    """Base class demonstrating encapsulation + abstraction"""
    
    def __init__(self, account_holder: str, account_number: str, initial_balance: float = 0.0):
        # Encapsulation: protected/private attributes with _
        self._account_holder = account_holder  # Protected: subclass can access
        self._account_number = account_number  # Protected
        self.__balance = float(initial_balance)  # Private: name mangled, not directly accessible
        self._transaction_history = []
        self._record_transaction("Account opened", initial_balance)
    
    # Encapsulation: controlled access via properties
    @property
    def balance(self) -> float:
        """Read-only access to balance"""
        return self.__balance
    
    @property
    def account_holder(self) -> str:
        return self._account_holder
    
    @property
    def account_number(self) -> str:
        # Mask all but last 4 digits for security
        return f"****{self._account_number[-4:]}"
    
    def deposit(self, amount: float):
        """Deposit money into account"""
        if amount <= 0:
            raise ValueError("Deposit amount must be positive")
        self.__balance += amount
        self._record_transaction("Deposit", amount)
        print(f"Deposited ₹{amount:.2f}. New balance: ₹{self.__balance:.2f}")
    
    def withdraw(self, amount: float):
        """Withdraw money - base implementation with balance check"""
        if amount <= 0:
            raise ValueError("Withdrawal amount must be positive")
        if amount > self.__balance:
            raise InsufficientFundsError(f"Insufficient funds. Balance: ₹{self.__balance:.2f}")
        self.__balance -= amount
        self._record_transaction("Withdrawal", -amount)
        print(f"Withdrew ₹{amount:.2f}. New balance: ₹{self.__balance:.2f}")
    
    def _record_transaction(self, txn_type: str, amount: float):
        """Protected method: internal use by class + subclasses"""
        self._transaction_history.append({
            "timestamp": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
            "type": txn_type,
            "amount": amount,
            "balance_after": self.__balance
        })
    
    def get_statement(self):
        """Print mini statement"""
        print(f"\n=== Statement for {self._account_holder} | {self.account_number} ===")
        for txn in self._transaction_history[-5:]:  # Last 5 transactions
            print(f"{txn['timestamp']} | {txn['type']:<15} | ₹{txn['amount']:>10.2f} | Bal: ₹{txn['balance_after']:.2f}")
        print(f"Current Balance: ₹{self.__balance:.2f}\n")
    
    @abstractmethod
    def account_type(self) -> str:
        """Abstract method: forces subclasses to implement"""
        pass

# === INHERITANCE ===
class SavingsAccount(BankAccount):
    """Inherits from BankAccount. Adds interest + withdrawal limits"""
    
    def __init__(self, account_holder: str, account_number: str, initial_balance: float = 0.0, interest_rate: float = 0.03):
        super().__init__(account_holder, account_number, initial_balance)  # Call parent constructor
        self._interest_rate = interest_rate
        self._withdrawal_limit = 50000  # Daily limit example
    
    def account_type(self) -> str:
        return "Savings"
    
    def apply_interest(self):
        """Savings-specific method"""
        interest = self.balance * self._interest_rate
        # Access private balance via name mangling - but better to use deposit
        self.deposit(interest)  # This updates __balance safely
        self._record_transaction("Interest Credit", 0)  # Already recorded in deposit, but shows we can extend
    
    def withdraw(self, amount: float):
        """Override parent method to add withdrawal limit"""
        if amount > self._withdrawal_limit:
            raise ValueError(f"Savings withdrawal limit is ₹{self._withdrawal_limit:.2f}")
        super().withdraw(amount)  # Call parent withdrawal logic

class CurrentAccount(BankAccount):
    """Inherits from BankAccount. Adds overdraft facility"""
    
    def __init__(self, account_holder: str, account_number: str, initial_balance: float = 0.0, overdraft_limit: float = 10000):
        super().__init__(account_holder, account_number, initial_balance)
        self._overdraft_limit = overdraft_limit
    
    def account_type(self) -> str:
        return "Current"
    
    def withdraw(self, amount: float):
        """Override: allows overdraft up to limit"""
        if amount <= 0:
            raise ValueError("Withdrawal amount must be positive")
        
        # Access private balance via property to check
        if amount > self.balance + self._overdraft_limit:
            raise InsufficientFundsError(
                f"Exceeds overdraft limit. Available: ₹{self.balance + self._overdraft_limit:.2f}"
            )
        
        # Directly manipulate private var because we're inside class hierarchy
        # Better approach: create protected method in parent for this
        self._BankAccount__balance -= amount  # Name mangling to access private
        self._record_transaction("Withdrawal", -amount)
        print(f"Withdrew ₹{amount:.2f}. New balance: ₹{self.balance:.2f}")
        if self.balance < 0:
            print(f"Warning: Account in overdraft by ₹{abs(self.balance):.2f}")

# === DEMO ===
if __name__ == "__main__":
    print("=== OOP Bank Account Demo ===")
    
    # 1. Encapsulation: can't directly set balance
    sav = SavingsAccount("Asha Kumar", "1234567890", 20000, interest_rate=0.04)
    print(f"Created {sav.account_type()} Account for {sav.account_holder}")
    print(f"Account No: {sav.account_number}")  # Masked
    print(f"Balance: ₹{sav.balance:.2f}")  # Read via property
    
    # sav.__balance = 999999  # This won't work - creates new attribute, doesn't touch real balance
    # sav._BankAccount__balance = 999999  # This would work but violates encapsulation
    
    sav.deposit(5000)
    sav.withdraw(2000)
    sav.apply_interest()
    sav.get_statement()
    
    print("\n" + "="*50 + "\n")
    
    cur = CurrentAccount("Rohan Enterprises", "9876543210", 5000, overdraft_limit=20000)
    print(f"Created {cur.account_type()} Account for {cur.account_holder}")
    cur.withdraw(15000)  # Uses overdraft
    cur.deposit(20000)
    cur.get_statement()
    
    # Polymorphism demo
    print("\n=== Polymorphism ===")
    accounts = [sav, cur]
    for acc in accounts:
        print(f"{acc.account_holder} has a {acc.account_type()} account with ₹{acc.balance:.2f}")