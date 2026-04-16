"""
Day 8 Program 10: Computed @property
Explanation: price is stored in _price. price_with_tax is @property with no setter.
It computes value on the fly from _price. It's read-only and always up to date.
If _price changes, price_with_tax automatically reflects it. Don't store derived data.
"""
class Product:
    def __init__(self, name, price):
        self.name = name
        self._price = price # Store base price

    @property
    def price(self):
        return self._price

    @price.setter
    def price(self, value):
        if value < 0:
            raise ValueError("Price cannot be negative")
        self._price = value

    @property
    def price_with_tax(self):
        # Computed property: no setter, read-only
        return round(self._price * 1.18, 2) # 18% GST

if __name__ == "__main__":
    p = Product("Laptop", 50000)
    print(f"Base: {p.price}, With GST: {p.price_with_tax}")
    p.price = 55000 # Update base price
    print(f"New base: {p.price}, New with GST: {p.price_with_tax}") # Auto updated