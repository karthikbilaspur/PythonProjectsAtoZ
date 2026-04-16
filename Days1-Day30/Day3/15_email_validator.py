# This program checks if an email looks valid using string methods
# Not full regex, just basic rules: has @ and. and not at start/end
def is_valid_email(email):
    return "@" in email and "." in email and not email.startswith("@") and not email.endswith(".")

email = input("Enter email: ")
print("Valid" if is_valid_email(email) else "Invalid")