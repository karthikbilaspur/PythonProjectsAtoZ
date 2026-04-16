# with = context manager. Auto handles setup/teardown like closing files
# You can make your own using class with __enter__ and __exit__
class Timer:
    def __enter__(self):
        import time
        self.start = time.time()
        print("Timer start")
    def __exit__(self, *args):
        import time
        print(f"Elapsed: {time.time() - self.start:.2f}s")

with Timer():
    sum(range(1000000)) # code to time