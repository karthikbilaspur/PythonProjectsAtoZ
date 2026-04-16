# Real-world use case. Each Item knows how to calculate its own subtotal. If you had a cart of Items, each would handle its own math. That’s the OOP idea: push logic into objects.class Item:
    def __init__(self, name, price, qty):
        self.name = name
        self.price = price
        self.qty = qty

    def subtotal(self):
        return self.price * self.qty  # derived value

if __name__ == "__main__":
    item = Item("Milk", 60, 2)
    print(f"{item.name} x{item.qty} = ₹{item.subtotal()}")