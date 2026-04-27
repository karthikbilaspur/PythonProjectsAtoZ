from abc import ABC, abstractmethod
from typing import Dict, List, Callable, Any
import threading

# ==================== 1. SINGLETON PATTERN ====================
# Use case: DB connection, config, logger - only one instance should exist

class SingletonMeta(type):
    """Thread-safe Singleton metaclass"""
    _instances: Dict[type, Any] = {}
    _lock: threading.Lock = threading.Lock()

    def __call__(cls, *args, **kwargs):
        # Double-checked locking for thread safety
        if cls not in cls._instances:
            with cls._lock:
                if cls not in cls._instances:
                    instance = super().__call__(*args, **kwargs)
                    cls._instances[cls] = instance
        return cls._instances[cls]

class DatabaseConnection(metaclass=SingletonMeta):
    """Example: Only one DB connection pool app-wide"""
    def __init__(self, db_url: str = "postgresql://localhost:5432/mydb"):
        # This __init__ only runs once due to SingletonMeta
        self.db_url = db_url
        self.connection_count = 0
        print(f"Creating DB connection to {db_url}")

    def connect(self):
        self.connection_count += 1
        return f"Connection #{self.connection_count} to {self.db_url}"

# ==================== 2. FACTORY PATTERN ====================
# Use case: Create objects without specifying exact class. Easy to extend.

class Notification(ABC):
    """Product interface"""
    @abstractmethod
    def send(self, message: str) -> str:
        pass

class EmailNotification(Notification):
    def __init__(self, smtp_server: str = "smtp.gmail.com"):
        self.smtp_server = smtp_server

    def send(self, message: str) -> str:
        return f"Email via {self.smtp_server}: {message}"

class SMSNotification(Notification):
    def __init__(self, provider: str = "twilio"):
        self.provider = provider

    def send(self, message: str) -> str:
        return f"SMS via {self.provider}: {message}"

class PushNotification(Notification):
    def __init__(self, service: str = "fcm"):
        self.service = service

    def send(self, message: str) -> str:
        return f"Push via {self.service}: {message}"

class NotificationFactory:
    """Factory: decides which class to instantiate"""
    _creators: Dict[str, Callable[..., Notification]] = {
        "email": lambda **kwargs: EmailNotification(**kwargs),
        "sms": lambda **kwargs: SMSNotification(**kwargs),
        "push": lambda **kwargs: PushNotification(**kwargs),
    }

    @classmethod
    def register_notification(cls, name: str, creator: Callable[..., Notification]):
        """Extend factory without modifying it - Open/Closed Principle"""
        cls._creators[name] = creator

    @classmethod
    def create(cls, notification_type: str, **kwargs) -> Notification:
        creator = cls._creators.get(notification_type.lower())
        if not creator:
            raise ValueError(f"Unknown notification type: {notification_type}. Available: {list(cls._creators.keys())}")
        return creator(**kwargs)

# ==================== 3. OBSERVER PATTERN ====================
# Use case: Event systems, UI updates, pub/sub. Subject notifies all observers.

class Observer(ABC):
    """Observer interface"""
    @abstractmethod
    def update(self, subject: "Subject", event_data: Any) -> None:
        pass

class Subject:
    """Subject that observers subscribe to"""
    def __init__(self):
        self._observers: List[Observer] = []

    def attach(self, observer: Observer) -> None:
        if observer not in self._observers:
            self._observers.append(observer)

    def detach(self, observer: Observer) -> None:
        self._observers.remove(observer)

    def notify(self, event_data: Any = None) -> None:
        """Notify all observers of state change"""
        for observer in self._observers:
            observer.update(self, event_data)

# Concrete example: Stock price updates
class Stock(Subject):
    def __init__(self, symbol: str, price: float):
        super().__init__()
        self._symbol = symbol
        self._price = price

    @property
    def symbol(self) -> str:
        return self._symbol

    @property
    def price(self) -> float:
        return self._price

    @price.setter
    def price(self, new_price: float) -> None:
        old_price = self._price
        self._price = new_price
        # Notify observers only if price actually changed
        if old_price!= new_price:
            self.notify({"symbol": self._symbol, "old_price": old_price, "new_price": new_price})

class StockDisplay(Observer):
    def __init__(self, name: str):
        self.name = name

    def update(self, subject: Subject, event_data: Any) -> None:
        print(f"[{self.name}] {event_data['symbol']} price changed: ${event_data['old_price']} -> ${event_data['new_price']}")

class StockLogger(Observer):
    def update(self, subject: Subject, event_data: Any) -> None:
        print(f"[LOGGER] Recorded price update for {event_data['symbol']}: {event_data['new_price']}")

# ==================== DEMO ====================
if __name__ == "__main__":
    print("=== 1. Singleton Demo ===")
    db1 = DatabaseConnection()
    db2 = DatabaseConnection() # Same instance
    print(f"Same object? {db1 is db2}") # True
    print(db1.connect())
    print(db2.connect()) # Connection count is 2, not 1, proves shared state

    print("\n=== 2. Factory Demo ===")
    email = NotificationFactory.create("email", smtp_server="smtp.sendgrid.com")
    sms = NotificationFactory.create("sms")
    print(email.send("Welcome!"))
    print(sms.send("Your OTP is 1234"))

    # Extend factory at runtime
    class SlackNotification(Notification):
        def send(self, message: str) -> str:
            return f"Slack: {message}"

    NotificationFactory.register_notification("slack", SlackNotification)
    slack = NotificationFactory.create("slack")
    print(slack.send("Deploy complete"))

    print("\n=== 3. Observer Demo ===")
    apple_stock = Stock("AAPL", 150.0)

    display1 = StockDisplay("Dashboard")
    display2 = StockDisplay("MobileApp")
    logger = StockLogger()

    apple_stock.attach(display1)
    apple_stock.attach(display2)
    apple_stock.attach(logger)

    apple_stock.price = 152.5 # All 3 observers notified
    apple_stock.price = 149.0 # All 3 observers notified again

    apple_stock.detach(display2)
    apple_stock.price = 155.0 # Only display1 + logger notified