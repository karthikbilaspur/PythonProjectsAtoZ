# This is a simple guessing game

import random  # Importing random module

# Generate a random number between 1 and 10
secret = random.randint(1, 10)

# Taking user guess
guess = int(input("Guess a number between 1 and 10: "))

# Checking if guess is correct
if guess == secret:
    print("Congratulations! You guessed it right.")
else:
    print("Wrong guess. The number was:", secret)