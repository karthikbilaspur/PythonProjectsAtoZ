# re.search finds first match of pattern in string 
# # \d+ = one or more digits 
import re 
text = "My number is 98765"
match = re.search(r'\d+', text) 
if match:     
   print("Found:", match.group())