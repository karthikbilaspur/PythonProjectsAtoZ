# This program uses the datetime module to print current date and time
# Also shows strftime for custom formatting
from datetime import datetime
now = datetime.now()
print("Now:", now)
print("Formatted:", now.strftime("%d-%m-%Y %H:%M:%S"))