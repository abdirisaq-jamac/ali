from django.shortcuts import render, get_object_or_404, redirect
from django.contrib.auth.decorators import login_required
from django.utils import timezone
from datetime import timedelta
from .models import Employee, Attendance
from django.http import HttpResponse

@login_required
def attendance_status(request):
    """
    Weekly attendance status view with statistics.
    Defaults to current week, allows navigation.
    """
    # Determine the week start date
    today = timezone.now().date()
    
    # Get week_offset from GET parameters (default to 0)
    try:
        week_offset = int(request.GET.get('week_offset', 0))
    except ValueError:
        week_offset = 0
        
    start_date_str = request.GET.get('start_date')
    
    if start_date_str:
        # If specific date provided (e.g. from date picker)
        try:
            target_date = timezone.datetime.strptime(start_date_str, '%Y-%m-%d').date()
            # Find the Monday of that week
            week_start = target_date - timedelta(days=weekday_from_sunday(target_date)) # Assuming Mon start? 
            # Standard ISO week starts Monday. Python weekday(): Mon=0, Sun=6.
            # Let's align with the user's weekly view which seems to be Mon-Sun.
            week_start = target_date - timedelta(days=target_date.weekday())
        except ValueError:
            week_start = today - timedelta(days=today.weekday())
    else:
        # Calculate based on offset from today
        # If offset is 0, it's this week.
        base_date = today + timedelta(weeks=week_offset)
        week_start = base_date - timedelta(days=base_date.weekday())

    week_end = week_start + timedelta(days=6)
    
    # Get all days in the week
    week_days = [week_start + timedelta(days=i) for i in range(7)]
    
    # Get all employees
    employees = Employee.objects.all().order_by('name')
    
    # Structure data: {employee_id: {
    #   'records': {date: attendance_record},
    #   'stats': {'present': 0, 'late': 0, 'absent': 0}
    # }}
    
    attendance_data = {}
    
    # Initialize for all employees
    for emp in employees:
        attendance_data[emp.pk] = {
            'employee': emp,
            'records': {},
            'stats': {'present': 0, 'late': 0, 'absent': 0}
        }
    
    # Fetch attendance records for the week
    attendances = Attendance.objects.filter(
        date__range=[week_start, week_end]
    ).select_related('employee')
    
    for att in attendances:
        emp_id = att.employee.pk
        if emp_id in attendance_data:
            attendance_data[emp_id]['records'][att.date] = att
            
            # Update stats
            if att.status == 'Present':
                attendance_data[emp_id]['stats']['present'] += 1
            elif att.status == 'Late':
                attendance_data[emp_id]['stats']['late'] += 1
            elif att.status == 'Absent':
                attendance_data[emp_id]['stats']['absent'] += 1
                
    context = {
        'attendance_data': attendance_data.values(),
        'week_days': week_days,
        'week_start': week_start,
        'week_end': week_end,
        'week_offset': week_offset,
        'prev_offset': week_offset - 1,
        'next_offset': week_offset + 1,
    }
    
    return render(request, 'ems/attendance_status.html', context)
