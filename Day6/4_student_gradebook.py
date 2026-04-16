class Student:
    def __init__(self, name):
        self.name = name
        self.grades = []  # attribute can be a list

    def add_grade(self, grade):
        self.grades.append(grade)  # modify the list inside the object

    def average(self):
        if not self.grades:  # guard against division by zero
            return 0
        return sum(self.grades) / len(self.grades)

if __name__ == "__main__":
    s = Student("Priya")
    s.add_grade(88)
    s.add_grade(92)
    s.add_grade(79)
    print(f"{s.name}'s average: {s.average():.2f}")