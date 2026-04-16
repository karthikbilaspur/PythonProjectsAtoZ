# 08_generator_expression.py
# Generator exp = like list comp but lazy, uses () not []. Saves memory
gen = (x**2 for x in range(5))
print("Next:", next(gen)) # 0
print("Next:", next(gen)) # 1
print("Rest:", list(gen)) # [4, 9, 16]