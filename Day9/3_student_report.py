"""
Day 9 Program 3: map + filter + any/all + zip
Explanation: zip pairs names with grades. map calculates average for each grade list.
filter keeps students with avg >= 85. any checks if anyone failed. all checks if all passed.
Functional tools replace loops for list processing and condition checks.
"""
students = ["Anu", "Ben", "Cara", "Dev"]
grades = [[88, 92, 79], [65, 70, 60], [95, 98, 91], [45, 50, 55]]

def generate_report(names, grade_lists):
    # zip pairs name with their grades
    paired = list(zip(names, grade_lists))
    # map to (name, avg) tuples
    with_avg = list(map(lambda p: (p[0], sum(p[1])/len(p[1])), paired))
    # filter honors students
    honors = list(filter(lambda p: p[1] >= 85, with_avg))
    # any/all for class stats
    anyone_failed = any(avg < 50 for _, avg in with_avg)
    all_passed = all(avg >= 50 for _, avg in with_avg)
    return with_avg, honors, anyone_failed, all_passed

if __name__ == "__main__":
    avgs, honors, failed, passed = generate_report(students, grades)
    print(f"Averages: {avgs}")
    print(f"Honors >=85: {honors}")
    print(f"Anyone failed: {failed}, All passed: {passed}")