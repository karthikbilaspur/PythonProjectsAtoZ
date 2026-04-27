import random
from collections import Counter

def roll_dice(num_dice=1, sides=6):
    """Roll num_dice number of dice with given sides"""
    return [random.randint(1, sides) for _ in range(num_dice)]

def show_dice_ascii(value):
    """Display a simple ASCII die face for 1-6"""
    faces = {
        1: "[ ]\n[ * ]\n[ ]",
        2: "[* ]\n[ ]\n[ *]",
        3: "[* ]\n[ * ]\n[ *]",
        4: "[* *]\n[ ]\n[* *]",
        5: "[* *]\n[ * ]\n[* *]",
        6: "[* *]\n[* *]\n[* *]"
    }
    return faces.get(value, f"[ {value} ]")

def main():
    print("=== Enhanced Dice Rolling Simulator ===")
    history = []

    while True:
        print("\nOptions:")
        print("1. Roll 1d6")
        print("2. Roll 2d6")
        print("3. Custom roll")
        print("4. Show stats")
        print("5. Quit")

        choice = input("Pick 1-5: ")

        if choice == "1":
            rolls = roll_dice(1, 6)
        elif choice == "2":
            rolls = roll_dice(2, 6)
        elif choice == "3":
            try:
                num = int(input("How many dice? "))
                sides = int(input("How many sides per die? "))
                if num < 1 or sides < 2:
                    print("Need at least 1 die and 2 sides.")
                    continue
                rolls = roll_dice(num, sides)
            except ValueError:
                print("Please enter whole numbers.")
                continue
        elif choice == "4":
            if not history:
                print("No rolls yet!")
                continue
            print(f"\nTotal rolls: {len(history)}")
            flat_rolls = [r for roll in history for r in roll]
            print(f"Average roll: {sum(flat_rolls) / len(flat_rolls):.2f}")
            most_common = Counter(flat_rolls).most_common(1)[0]
            print(f"Most common: {most_common[0]} rolled {most_common[1]} times")
            continue
        elif choice == "5":
            print("Thanks for rolling!")
            break
        else:
            print("Invalid choice.")
            continue

        # Show results
        history.append(rolls)
        print("\nYou rolled:")
        for r in rolls:
            if len(rolls) <= 6 and all(1 <= x <= 6 for x in rolls):
                print(show_dice_ascii(r))
            else:
                print(f"[ {r} ]")

        if len(rolls) > 1:
            print(f"Total: {sum(rolls)}")

if __name__ == "__main__":
    main()