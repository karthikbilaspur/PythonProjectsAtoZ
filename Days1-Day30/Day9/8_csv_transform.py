"""
Day 8 Program 8: map + filter + dict Comprehension for CSV-like Data
Explanation: Simulate CSV rows as list of dicts. filter removes inactive users.
map transforms each row: add full_name, calc age from birth_year, drop birth_year.
Dict comprehension rebuilds row. Shows functional ETL: clean and reshape data.
"""
from datetime import datetime

users = [
    {"id": 1, "first": "Amit", "last": "Shah", "birth_year": 1995, "active": True},
    {"id": 2, "first": "Sneha", "last": "Patel", "birth_year": 1988, "active": False},
    {"id": 3, "first": "Vikram", "last": "Rao", "birth_year": 2000, "active": True},
    {"id": 4, "first": "Diya", "last": "Menon", "birth_year": 1992, "active": True}
]

def transform_users(data):
    current_year = datetime.now().year
    # filter: keep active only
    active = filter(lambda u: u["active"], data)
    # map: transform each user dict
    transformed = map(
        lambda u: {
            "id": u["id"],
            "full_name": f"{u['first']} {u['last']}",
            "age": current_year - u["birth_year"]
        },
        active
    )
    return list(transformed)

if __name__ == "__main__":
    result = transform_users(users)
    for r in result:
        print(r)