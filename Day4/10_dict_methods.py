# This program shows useful dict methods: keys(), values(), items(), update()
d = {"a": 1, "b": 2} 
print("Keys:", list(d.keys())) 
print("Values:", list(d.values())) 
d.update({"c": 3, "b": 20}) 
#add c, overwrite b 
print("After update:", d) 
print("Get with default:", d.get("z", 0))