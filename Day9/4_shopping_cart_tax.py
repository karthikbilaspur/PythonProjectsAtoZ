"""
Day 9 Program 4: Nested map + lambda + reduce for Totals
Explanation: Cart has items with price/qty. First map calculates line subtotal: price*qty.
Second map adds 18% GST to each subtotal. reduce sums everything for grand total.
Each map is a pure transformation. No mutation of original cart. Functional style.
"""
from functools import reduce

cart = [
    {"item": "Laptop", "price": 50000, "qty": 1},
    {"item": "Mouse", "price": 800, "qty": 2},
    {"item": "Keyboard", "price": 1500, "qty": 1},
    {"item": "Monitor", "price": 12000, "qty": 2}
]

def calculate_bill(items, tax_rate=0.18):
    # map 1: compute subtotal for each line
    subtotals = map(lambda i: i["price"] * i["qty"], items)
    # map 2: add tax to each subtotal
    with_tax = map(lambda s: round(s * (1 + tax_rate), 2), subtotals)
    # reduce: sum all with tax
    grand_total = reduce(lambda acc, x: acc + x, with_tax, 0)
    return list(subtotals), list(with_tax), grand_total

if __name__ == "__main__":
    subs, taxed, total = calculate_bill(cart)
    print(f"Subtotals: {subs}")
    print(f"With 18% GST: {taxed}")
    print(f"Grand Total: ₹{total}")