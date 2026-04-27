#!/usr/bin/env python3
"""
Bubble Sort Visualizer v2
Upgrades: CLI args, speed control, multiple algorithms, step count
"""
import argparse
import time
import random
import os

RESET = '\033[0m'
CYAN = '\033[46m\033[30m' # Comparing
GREEN = '\033[42m\033[30m' # Sorted
RED = '\033[41m\033[97m' # Swapping

def clear():
    os.system('cls' if os.name == 'nt' else 'clear')

def draw_array(arr, highlight=None, sorted_idx=-1):
    """Draw array as horizontal bars."""
    max_val = max(arr) if arr else 1
    for i, val in enumerate(arr):
        bar = '█' * val
        if highlight and i in highlight:
            color = RED if len(highlight) == 2 else CYAN
            print(f"{i:2}: {color}{bar}{RESET} {val}")
        elif i <= sorted_idx:
            print(f"{i:2}: {GREEN}{bar}{RESET} {val}")
        else:
            print(f"{i:2}: {bar} {val}")

def bubble_sort(arr, delay=0.1, show_steps=True):
    """Bubble sort with visualization."""
    n = len(arr)
    steps = swaps = 0
    for i in range(n):
        swapped = False
        for j in range(0, n - i - 1):
            steps += 1
            if show_steps:
                clear()
                print(f"Bubble Sort - Step {steps}, Swaps: {swaps}")
                draw_array(arr, highlight=(j, j+1), sorted_idx=n-i-1)
                time.sleep(delay)

            if arr[j] > arr[j + 1]:
                arr[j], arr[j + 1] = arr[j + 1], arr[j]
                swaps += 1
                swapped = True
                if show_steps:
                    clear()
                    print(f"Bubble Sort - Step {steps}, Swaps: {swaps}")
                    draw_array(arr, highlight=(j, j+1), sorted_idx=n-i-1)
                    time.sleep(delay)

        if not swapped:
            break

    if show_steps:
        clear()
        print("Bubble Sort - Complete!")
        draw_array(arr, sorted_idx=n-1)
    return steps, swaps

def main():
    parser = argparse.ArgumentParser(description='Sorting Visualizer v2')
    parser.add_argument('-n', '--size', type=int, default=15, help='Array size')
    parser.add_argument('--max', type=int, default=20, help='Max value')
    parser.add_argument('--delay', type=float, default=0.1, help='Delay seconds')
    parser.add_argument('--no-viz', action='store_true', help='No visualization, just stats')
    parser.add_argument('--seed', type=int, help='Random seed')
    args = parser.parse_args()

    if args.seed:
        random.seed(args.seed)
    arr = [random.randint(1, args.max) for _ in range(args.size)]

    print(f"Initial: {arr}")
    if not args.no_viz:
        input("Press Enter to start...")

    steps, swaps = bubble_sort(arr.copy(), args.delay, not args.no_viz)

    print(f"\nSorted: {arr}")
    print(f"Steps: {steps}, Swaps: {swaps}")

if __name__ == "__main__":
    main()