# This program shows enumerate() for index+value and zip() to pair lists
fruits = ["apple", "banana", "cherry"]
prices = [1.2, 0.5, 2.0]

for i, fruit in enumerate(fruits, start=1):
    print(f"{i}. {fruit}")

for fruit, price in zip(fruits, prices):
    print(f"{fruit}: ${price}")