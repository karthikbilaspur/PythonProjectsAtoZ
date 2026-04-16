# re.sub replaces pattern with new string
import re
text = "I have 2 cats and 3 dogs"
new = re.sub(r'\d+', 'X', text)
print(new) # I have X cats and X dogs