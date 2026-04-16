# This program reads arguments passed when running: python file.py hello 123
# sys.argv[0] is script name, argv[1:] are your args
import sys
print("Script name:", sys.argv[0])
print("Args passed:", sys.argv[1:])