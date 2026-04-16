"""
Day 7 Program 9: Inheritance for Permission Systems
Explanation: Admin is a User with extra powers. Base User can_delete() returns False.
Admin overrides can_delete() to return True. This lets us check permissions without
using isinstance. We just ask the object: can you delete? Polymorphism handles the rest.
"""

class User:
    def __init__(self, username):
        self.username = username

    def can_delete(self):
        return False # Default: regular users cannot delete

class Admin(User): # Admin gets everything User has
    def can_delete(self): # Override to grant permission
        return True

def delete_post(user, post_id):
    # Function doesn't care if user is User or Admin
    # It just asks the object what it's allowed to do
    if user.can_delete():
        print(f"{user.username} deleted post {post_id}")
    else:
        print(f"{user.username} cannot delete posts")

if __name__ == "__main__":
    u = User("guest")
    a = Admin("root")
    delete_post(u, 101) # cannot delete
    delete_post(a, 101) # can delete