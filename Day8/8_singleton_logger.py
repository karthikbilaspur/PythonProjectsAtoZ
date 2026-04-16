"""
Day 8 Program 8: Singleton Pattern with @classmethod
Explanation: Singleton = only one instance allowed. _instance is class variable storing
the single object. get_instance checks if it exists. If not, create it. If yes, return same.
All calls to Logger.get_instance() return the exact same object. Useful for logs, configs.
"""
class Logger:
    _instance = None # Class var holds the single instance

    def __init__(self):
        self.logs = [] # Instance attribute

    @classmethod
    def get_instance(cls):
        # If no instance exists, make one
        if cls._instance is None:
            cls._instance = cls() # cls() calls __init__
        return cls._instance # Always return same object

    def log(self, msg):
        self.logs.append(msg)

if __name__ == "__main__":
    log1 = Logger.get_instance()
    log2 = Logger.get_instance()
    print(log1 is log2) # True: same object
    log1.log("Error occurred")
    log2.log("User login")
    print(log1.logs) # ['Error occurred', 'User login']