"""
Day 9 Program 1: map + filter + reduce Pipeline
Explanation: Functional style chains operations without loops.
1. filter keeps employees with salary > 50000
2. map extracts just the salary
3. reduce sums them
No temp variables or for-loops. Each step transforms data immutably.
"""
from functools import reduce

employees = [
    {"name": "Arjun", "dept": "Eng", "salary": 80000},
    {"name": "Neha", "dept": "HR", "salary": 45000},
    {"name": "Riya", "dept": "Eng", "salary": 95000},
    {"name": "Kabir", "dept": "Sales", "salary": 40000},
    {"name": "Priya", "dept": "Eng", "salary": 120000}
]

def run_pipeline():
    # Step 1: filter high earners
    high_earners = filter(lambda e: e["salary"] > 50000, employees)
    # Step 2: map to just salaries
    salaries = map(lambda e: e["salary"], high_earners)
    # Step 3: reduce to total payroll
    total_payroll = reduce(lambda acc, sal: acc + sal, salaries, 0)
    return total_payroll

if __name__ == "__main__":
    result = run_pipeline()
    print(f"Total payroll for >50k earners: ₹{result}")
    # Pipeline: 80000 + 95000 + 120000 = 295000