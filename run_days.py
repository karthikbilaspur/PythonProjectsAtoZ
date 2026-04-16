import subprocess
import os

def run_day(day):
    folder = f"Day{day}"
    filename = f"Day{day}Files.py"
    filepath = os.path.join(folder, filename)

    if not os.path.exists(filepath):
        print(f"❌ {filepath} not found.")
        return

    try:
        print(f"\n▶ Running {filepath}...\n")
        subprocess.run(["python", filepath])
    except Exception as e:
        print(f"⚠️ Error: {e}")

def main():
    while True:
        user_input = input("Enter day (1-30) or 'q' to quit: ")

        if user_input.lower() == 'q':
            print("👋 Exiting...")
            break

        if user_input.isdigit():
            day = int(user_input)

            if 1 <= day <= 30:
                run_day(day)
            else:
                print("❌ Enter a number between 1 and 30.")
        else:
            print("❌ Invalid input.")

if __name__ == "__main__":
    main()