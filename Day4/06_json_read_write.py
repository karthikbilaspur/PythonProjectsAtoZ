# This program dumps dict to JSON file and loads it back
# JSON is used for APIs and configs. json.dumps = dict to string
import json
person = {"name": "Eve", "age": 28, "skills": ["Python", "SQL"]}

with open("person.json", "w") as f:
    json.dump(person, f, indent=2)

with open("person.json", "r") as f:
    loaded = json.load(f)
    print("Loaded:", loaded)