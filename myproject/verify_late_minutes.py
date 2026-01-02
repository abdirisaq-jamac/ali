import os
import django
from datetime import time, date

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'myproject.settings')
django.setup()

from ems.models import Attendance

# Mock an attendance object
print("Running Late Minutes Verification...")
a = Attendance()
a.status = 'Late'
a.time_in = time(8, 15) # 15 mins late
print(f"Time In: {a.time_in}, Late Minutes: {a.late_minutes}")

a.time_in = time(8, 45) # 45 mins late
print(f"Time In: {a.time_in}, Late Minutes: {a.late_minutes}")

a.time_in = time(8, 0) # On time
print(f"Time In: {a.time_in}, Late Minutes: {a.late_minutes}")

a.status = 'Present' 
a.time_in = time(8, 15) # Late but marked Present
print(f"Status: {a.status}, Time In: {a.time_in}, Late Minutes: {a.late_minutes}")
