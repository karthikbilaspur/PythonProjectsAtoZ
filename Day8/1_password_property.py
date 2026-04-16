"""
Day 8 Program 1: @property with Setter Validation
Explanation: _password is 'private' by convention. @property lets us access it like an attribute:
user.password instead of user.get_password(). The setter runs when we assign: user.password = "abc".
We validate length here. This is encapsulation: control how data is read/written.
"""
class User:
    def __init__(self, username):
        self.username = username
        self._password = None # _ prefix = "private", don't touch directly

    @property
    def password(self):
        # Getter: runs when you do user.password
        return self._password

    @password.setter
    def password(self, value):
        # Setter: runs when you do user.password = value
        if len(value) < 8:
            raise ValueError("Password must be at least 8 characters")
        self._password = value # Only set if validation passes

if __name__ == "__main__":
    u = User("dev")
    u.password = "secure123" # Calls setter, passes validation
    print(u.password) # Calls getter
    # u.password = "short" # Uncomment to see ValueError