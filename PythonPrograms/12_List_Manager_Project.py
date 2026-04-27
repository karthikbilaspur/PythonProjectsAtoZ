# List Manager Project
# This project combines multiple list operations into one program

# Initial list (you can modify or take input)
numbers = [5, 2, 9, 1, 3, 2, 4]

while True:
    # Display menu
    print("\n--- LIST MANAGER MENU ---")
    print("1. Display List")
    print("2. Sum of Elements")
    print("3. Find Maximum")
    print("4. Find Minimum")
    print("5. Count Even and Odd")
    print("6. Reverse List")
    print("7. Search Element")
    print("8. Remove Duplicates")
    print("9. Sort List")
    print("10. Merge with Another List")
    print("0. Exit")

    # Take user choice
    choice = int(input("Enter your choice: "))

    # 1. Display List
    if choice == 1:
        # Prints the list
        print("List:", numbers)

    # 2. Sum of Elements
    elif choice == 2:
        total = 0
        for num in numbers:
            total += num
        print("Sum:", total)

    # 3. Find Maximum
    elif choice == 3:
        max_num = numbers[0]
        for num in numbers:
            if num > max_num:
                max_num = num
        print("Maximum:", max_num)

    # 4. Find Minimum
    elif choice == 4:
        min_num = numbers[0]
        for num in numbers:
            if num < min_num:
                min_num = num
        print("Minimum:", min_num)

    # 5. Count Even and Odd
    elif choice == 5:
        even = 0
        odd = 0
        for num in numbers:
            if num % 2 == 0:
                even += 1
            else:
                odd += 1
        print("Even:", even, "Odd:", odd)

    # 6. Reverse List
    elif choice == 6:
        reversed_list = numbers[::-1]
        print("Reversed List:", reversed_list)

    # 7. Search Element
    elif choice == 7:
        search = int(input("Enter number to search: "))
        if search in numbers:
            print("Element found")
        else:
            print("Element not found")

    # 8. Remove Duplicates
    elif choice == 8:
        unique = []
        for num in numbers:
            if num not in unique:
                unique.append(num)
        print("Without duplicates:", unique)

    # 9. Sort List
    elif choice == 9:
        numbers.sort()
        print("Sorted List:", numbers)

    # 10. Merge Lists
    elif choice == 10:
        # Taking another list from user
        new_list = list(map(int, input("Enter numbers separated by space: ").split()))
        
        merged = numbers + new_list
        print("Merged List:", merged)

    # Exit condition
    elif choice == 0:
        print("Exiting program...")
        break

    else:
        print("Invalid choice. Try again.")