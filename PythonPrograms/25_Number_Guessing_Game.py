import random
import os

HIGH_SCORE_FILE = "highscore.txt"

def load_high_score():
    if os.path.exists(HIGH_SCORE_FILE):
        with open(HIGH_SCORE_FILE, "r") as f:
            try:
                return int(f.read())
            except ValueError:
                return None
    return None

def save_high_score(score):
    with open(HIGH_SCORE_FILE, "w") as f:
        f.write(str(score))

def choose_difficulty():
    print("\nChoose difficulty:")
    print("1. Easy: 1-50, 10 attempts")
    print("2. Medium: 1-100, 7 attempts") 
    print("3. Hard: 1-500, 5 attempts")
    
    while True:
        choice = input("Enter 1, 2, or 3: ")
        if choice == "1":
            return 1, 50, 10
        elif choice == "2":
            return 1, 100, 7
        elif choice == "3":
            return 1, 500, 5
        else:
            print("Invalid choice. Pick 1, 2, or 3.")

def play_round():
    low, high, max_attempts = choose_difficulty()
    secret_number = random.randint(low, high)
    attempts = 0
    
    print(f"\nI'm thinking of a number between {low} and {high}.")
    print(f"You have {max_attempts} attempts.")
    
    while attempts < max_attempts:
        guess = input(f"\nAttempt {attempts + 1}/{max_attempts}. Your guess: ")
        
        if not guess.isdigit():
            print("Please enter a whole number.")
            continue
            
        guess = int(guess)
        attempts += 1
        
        if guess < low or guess > high:
            print(f"Stay between {low} and {high}!")
            continue
            
        if guess == secret_number:
            print(f"Correct! You got it in {attempts} attempts.")
            
            # Check for new high score
            best_score = load_high_score()
            if best_score is None or attempts < best_score:
                print(f"New high score! Previous best was {best_score}.")
                save_high_score(attempts)
            else:
                print(f"Best score so far is {best_score} attempts.")
            return True
            
        # Give hints
        if guess < secret_number:
            print("Too low!")
        else:
            print("Too high!")
            
        # Bonus hint after 3 wrong guesses
        if attempts == 3:
            if secret_number % 2 == 0:
                print("Hint: The number is even.")
            else:
                print("Hint: The number is odd.")
    
    print(f"\nOut of attempts! The number was {secret_number}.")
    return False

def main():
    print("=== Enhanced Number Guessing Game ===")
    best_score = load_high_score()
    if best_score:
        print(f"Current high score: {best_score} attempts")
    
    while True:
        play_round()
        again = input("\nPlay again? y/n: ").lower()
        if again != 'y':
            print("Thanks for playing!")
            break

if __name__ == "__main__":
    main()