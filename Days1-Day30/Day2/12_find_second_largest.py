nums = [int(i) for i in input("Enter numbers: ").split()]
nums = list(set(nums)) # remove duplicates
nums.sort()
print("Second largest:", nums[-2] if len(nums) >= 2 else "Not enough elements")