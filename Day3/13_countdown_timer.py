# This program makes a simple countdown using time.sleep()
# Demonstrates importing time and loops with delay
import time
n = int(input("Countdown from: "))
for i in range(n, 0, -1):
    print(i)
    time.sleep(1)
print("Time's up!")