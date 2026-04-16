"""
Day 10 Program 10: Full Project Structure + Absolute & Relative Imports
Explanation: This simulates a real project layout:
project/
  main.py <- this file
  config.py
  utils/
    __init__.py
    helpers.py
    validators.py

main.py uses absolute imports: from utils.helpers import greet
helpers.py could use relative: from.validators import is_email
Shows how larger projects organize code across folders.
"""
import sys
import os
# Add parent dir to path so we can run this file directly
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

# Absolute imports: start from project root
from project import config
try:
    from project.utils.helpers import greet, format_currency
    from project.utils.validators import is_email
except ImportError:
    print("Note: Create utils/helpers.py and utils/validators.py to make imports work")
    def greet(name): return f"Hello {name}"
    def format_currency(x): return f"₹{x}"
    def is_email(x): return "@" in x

def run_app():
    print(f"App: {config.APP_NAME} v{config.VERSION}")
    print(greet("Developer"))
    print(f"Price: {format_currency(1299)}")
    print(f"Is 'test@mail.com' email? {is_email('test@mail.com')}")

if __name__ == "__main__":
    run_app()