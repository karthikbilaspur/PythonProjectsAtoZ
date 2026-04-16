"""
Day 8 Program 7: @property Setter with Range Validation
Explanation: Grades must be 0-100. Setter checks range before storing in _grade.
If invalid, raise ValueError. This stops bad data at the entry point. Object stays valid.
grade can be accessed like attribute but has validation logic behind it.
"""
class Student:
    def __init__(self, name, grade):
        self.name = name
        self._grade = None
        self.grade = grade # Use setter for validation

    @property
    def grade(self):
        return self._grade

    @grade.setter
    def grade(self, value):
        if not 0 <= value <= 100:
            raise ValueError("Grade must be between 0 and 100")
        self._grade = value

if __name__ == "__main__":
    s = Student("Kabir", 88)
    print(f"{s.name}: {s.grade}")
    s.grade = 95 # Valid update
    print(f"Updated: {s.grade}")
    # s.grade = 105 # Uncomment: ValueError