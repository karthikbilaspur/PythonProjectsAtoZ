"""
Day 7 Runner: Import and run all 10 program demos
Run this file to see output from each inheritance/polymorphism concept
"""
print("="*50)
print("DAY 7: OOP INTERMEDIATE - RUNNING ALL PROGRAMS")
print("="*50)

import importlib

programs = [
    "1_animal_sounds", "2_employee_manager", "3_vector_add", "4_card_str_repr",
    "5_shape_polymorphism", "6_savings_account", "7_song_eq", "8_countdown_iter",
    "9_user_admin", "10_file_lt"
]

for i, prog in enumerate(programs, 1):
    print(f"\n--- Program {i}: {prog} ---")
    module = importlib.import_module(prog)

    if i == 1:
        animals = [module.Dog("Bruno"), module.Cat("Whiskers"), module.Animal("Thing")]
        for a in animals: print(a.speak())
    elif i == 2:
        e = module.Employee("Arjun", 50000)
        m = module.Manager("Neha", 80000, 20000)
        print(f"{e.name} pay: {e.total_pay()}"); print(f"{m.name} pay: {m.total_pay()}")
    elif i == 3:
        v1, v2 = module.Vector2D(2, 3), module.Vector2D(5, 1)
        print(v1 + v2)
    elif i == 4:
        c = module.Card("Ace", "Spades")
        print(c); print(repr(c)); print([c])
    elif i == 5:
        shapes = [module.Square(4), module.Circle(3), module.Square(2)]
        print(f"Total area: {module.total_area(shapes):.2f}")
    elif i == 6:
        s = module.SavingsAccount(1000, 0.04)
        print(s.withdraw(400)); print(s.withdraw(200))
    elif i == 7:
        s1, s2, s3 = module.Song("Kesariya","Arijit"), module.Song("Kesariya","Arijit"), module.Song("Kesariya","Pritam")
        print(s1 == s2); print(s1 == s3); print(s1 is s2)
    elif i == 8:
        for num in module.CountDown(5): print(num)
    elif i == 9:
        u, a = module.User("guest"), module.Admin("root")
        module.delete_post(u, 101); module.delete_post(a, 101)
    elif i == 10:
        files = [module.File("video.mp4",50000000), module.File("doc.txt",1200), module.File("image.png",340000)]
        for f in sorted(files): print(f)

print("\n" + "="*50)
print("All Day 7 programs completed!")