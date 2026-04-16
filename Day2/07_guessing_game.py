import random
target = random.randint(1, 20)
while True:
    guess = int(input("Guess 1-20: "))
    if guess == target:
        print("Correct!")
        break
    print("Too high" if guess > target else "Too low")