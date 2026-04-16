# re.findall returns list of all matches
import re
text = "Emails: a@b.com and x@y.net"
emails = re.findall(r'\S+@\S+', text)
print(emails)