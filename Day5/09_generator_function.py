# yield makes function a generator. Produces values one at a time
def countdown(n):
    while n > 0:
        yield n
        n -= 1

for num in countdown(3):
    print(num)