# This program calculates age from birth year using datetime
# Shows date arithmetic and.year attribute
from datetime import datetime
birth_year = int(input("Enter birth year: "))
current_year = datetime.now().year
print("Your age:", current_year - birth_year)