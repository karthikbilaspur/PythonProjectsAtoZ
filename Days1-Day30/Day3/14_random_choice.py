# This program uses random.choice() to pick from a list
# Also shows random.randint() for dice roll
import random
options = input("Enter choices separated by space: ").split()
print("Random pick:", random.choice(options))
print("Dice roll:", random.randint(1, 6))