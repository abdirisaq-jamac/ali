from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required, user_passes_test, permission_required
from django.contrib.auth.models import User
from django.contrib.auth import update_session_auth_hash
from django.contrib.auth.forms import PasswordChangeForm
from django.contrib import messages
from django.db.models import Count, Q, Case, When, F, Value, IntegerField, Min
from django.http import HttpResponse, JsonResponse
from django.utils import timezone
from datetime import datetime, timedelta
import json

from .models import Employee, Attendance, Profile
from .forms import EmployeeForm, AttendanceForm, ProfileForm, ReportFilterForm, UserCreateForm, UserUpdateForm

# Utility imports for export functionality
from django.template.loader import render_to_string
from io import BytesIO
try:
    from reportlab.pdfgen import canvas
    from reportlab.lib.pagesizes import letter, A4
    from reportlab.lib import colors
    from reportlab.platypus import SimpleDocTemplate, Table, TableStyle, Paragraph, Spacer
    from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
    from reportlab.lib.units import inch
    PDF_AVAILABLE = True
except ImportError:
    PDF_AVAILABLE = False

try:
    import openpyxl
    from openpyxl.styles import Font, Alignment, PatternFill
    EXCEL_AVAILABLE = True
except ImportError:
    EXCEL_AVAILABLE = False


# ============= DASHBOARD =============
@login_required
def dashboard(request):
    """Dashboard with analytics and statistics"""
    total_employees = Employee.objects.count()
    male_count = Employee.objects.filter(gender='Male').count()
    female_count = Employee.objects.filter(gender='Female').count()
    
    # Education level breakdown
    education_stats = Employee.objects.values('education_level').annotate(count=Count('id'))
    
    # Attendance statistics
    total_attendance = Attendance.objects.count()
    today = timezone.now().date()
    today_attendance = Attendance.objects.filter(date=today).count()
    
    today_present = Attendance.objects.filter(date=today, status='Present').count()
    today_late = Attendance.objects.filter(date=today, status='Late').count()
    today_absent = Attendance.objects.filter(date=today, status='Absent').count()
    
    # Recent attendance records
    recent_attendance = Attendance.objects.select_related('employee').order_by('-date', '-created_at')[:5]
    
    # Recent employees
    recent_employees = Employee.objects.order_by('-created_at')[:5]
    
    context = {
        'total_employees': total_employees,
        'male_count': male_count,
        'female_count': female_count,
        'education_stats': education_stats,
        'total_attendance': total_attendance,
        'today_attendance': today_attendance,
        'today_present': today_present,
        'today_late': today_late,
        'today_absent': today_absent,
        'recent_attendance': recent_attendance,
        'recent_employees': recent_employees,
    }
    
    return render(request, 'ems/dashboard.html', context)


# ============= EMPLOYEE VIEWS =============
@login_required
@permission_required('ems.view_employee_registry', raise_exception=True)
def employee_list(request):
    """List all employees"""
    from django.core.paginator import Paginator, EmptyPage, PageNotAnInteger
    
    employees = Employee.objects.all()
    
    # Search functionality
    search = request.GET.get('search', '')
    if search:
        employees = employees.filter(
            Q(name__icontains=search) | 
            Q(employee_id__icontains=search) |
            Q(title__icontains=search)
        )
    
    # Filter by gender
    gender_filter = request.GET.get('gender', '')
    if gender_filter:
        employees = employees.filter(gender=gender_filter)
    
    # Pagination - 12 employees per page
    paginator = Paginator(employees, 12)
    page = request.GET.get('page', 1)
    
    try:
        employees_page = paginator.page(page)
    except PageNotAnInteger:
        employees_page = paginator.page(1)
    except EmptyPage:
        employees_page = paginator.page(paginator.num_pages)
    
    context = {
        'employees': employees_page,
        'search': search,
        'gender_filter': gender_filter,
    }
    return render(request, 'ems/employee_list.html', context)



@login_required
@permission_required('ems.add_employee', raise_exception=True)
def employee_create(request):
    """Create new employee"""
    if request.method == 'POST':
        form = EmployeeForm(request.POST, request.FILES)
        if form.is_valid():
            employee = form.save()
            messages.success(request, f'Employee {employee.name} created successfully!')
            return redirect('employee_list')
    else:
        form = EmployeeForm()
    
    context = {'form': form, 'action': 'Create'}
    return render(request, 'ems/employee_form.html', context)


@login_required
@permission_required('ems.change_employee', raise_exception=True)
def employee_update(request, pk):
    """Update employee"""
    employee = get_object_or_404(Employee, pk=pk)
    
    if request.method == 'POST':
        form = EmployeeForm(request.POST, request.FILES, instance=employee)
        if form.is_valid():
            employee = form.save()
            messages.success(request, f'Employee {employee.name} updated successfully!')
            return redirect('employee_list')
    else:
        form = EmployeeForm(instance=employee)
    
    context = {'form': form, 'employee': employee, 'action': 'Update'}
    return render(request, 'ems/employee_form.html', context)


@login_required
@permission_required('ems.delete_employee', raise_exception=True)
def employee_delete(request, pk):
    """Delete employee"""
    employee = get_object_or_404(Employee, pk=pk)
    
    if request.method == 'POST':
        name = employee.name
        employee.delete()
        messages.success(request, f'Employee {name} deleted successfully!')
        return redirect('employee_list')
    
    context = {'employee': employee}
    return render(request, 'ems/employee_confirm_delete.html', context)


@login_required
def employee_detail(request, pk):
    """View employee details"""
    employee = get_object_or_404(Employee, pk=pk)
    attendances = employee.attendances.all().order_by('-date')
    
    # Calculate summary stats
    present_count = attendances.filter(status='Present').count()
    late_count = attendances.filter(status='Late').count()
    absent_count = attendances.filter(status='Absent').count()
    
    context = {
        'employee': employee,
        'attendances': attendances,
        'present_count': present_count,
        'late_count': late_count,
        'absent_count': absent_count,
    }
    return render(request, 'ems/employee_detail.html', context)


@login_required
def employee_export_pdf(request, pk):
    """Export employee details to PDF"""
    if not PDF_AVAILABLE:
        messages.error(request, 'PDF export is not available. Please install reportlab.')
        return redirect('employee_detail', pk=pk)
    
    employee = get_object_or_404(Employee, pk=pk)
    attendances = employee.attendances.all()[:20]
    
    response = HttpResponse(content_type='application/pdf')
    response['Content-Disposition'] = f'attachment; filename="employee_{employee.employee_id}.pdf"'
    
    buffer = BytesIO()
    doc = SimpleDocTemplate(buffer, pagesize=A4)
    elements = []
    
    styles = getSampleStyleSheet()
    title_style = ParagraphStyle(
        'CustomTitle',
        parent=styles['Heading1'],
        fontSize=20,
        textColor=colors.HexColor('#1e40af'),
        spaceAfter=20,
        alignment=1
    )
    
    subtitle_style = ParagraphStyle(
        'Subtitle',
        parent=styles['Normal'],
        fontSize=12,
        textColor=colors.HexColor('#6b7280'),
        spaceAfter=10,
        alignment=1
    )
    
    section_style = ParagraphStyle(
        'Section',
        parent=styles['Heading2'],
        fontSize=14,
        textColor=colors.HexColor('#047857'),
        spaceBefore=20,
        spaceAfter=10
    )
    
    # Title
    elements.append(Paragraph(f"Employee Profile: {employee.name}", title_style))
    elements.append(Paragraph(f"{employee.title}", subtitle_style))
    elements.append(Spacer(1, 0.3 * inch))
    
    # Personal Information
    elements.append(Paragraph("Personal Information", section_style))
    personal_data = [
        ['Employee ID', employee.employee_id],
        ['Full Name', employee.name],
        ['Gender', employee.gender],
        ['Age', f'{employee.age} years'],
        ['Phone', employee.phone or 'N/A'],
        ['Address', employee.address or 'N/A'],
        ['Education', employee.education_level or 'N/A'],
    ]
    
    personal_table = Table(personal_data, colWidths=[2*inch, 4*inch])
    personal_table.setStyle(TableStyle([
        ('BACKGROUND', (0, 0), (0, -1), colors.HexColor('#f3f4f6')),
        ('FONTNAME', (0, 0), (0, -1), 'Helvetica-Bold'),
        ('GRID', (0, 0), (-1, -1), 0.5, colors.HexColor('#e5e7eb')),
        ('PADDING', (0, 0), (-1, -1), 8),
    ]))
    elements.append(personal_table)
    
    # Work Information
    elements.append(Paragraph("Work Information", section_style))
    work_data = [
        ['Form Number', employee.form_number or 'N/A'],
        ['Faculty/Department', employee.faculty or 'N/A'],
        ['Registered On', employee.created_at.strftime('%B %d, %Y')],
        ['Last Updated', employee.updated_at.strftime('%B %d, %Y')],
    ]
    
    work_table = Table(work_data, colWidths=[2*inch, 4*inch])
    work_table.setStyle(TableStyle([
        ('BACKGROUND', (0, 0), (0, -1), colors.HexColor('#f3f4f6')),
        ('FONTNAME', (0, 0), (0, -1), 'Helvetica-Bold'),
        ('GRID', (0, 0), (-1, -1), 0.5, colors.HexColor('#e5e7eb')),
        ('PADDING', (0, 0), (-1, -1), 8),
    ]))
    elements.append(work_table)
    
    # Attendance Records
    if attendances:
        elements.append(Paragraph("Recent Attendance Records", section_style))
        att_data = [['Date', 'Status', 'Time In', 'Time Out', 'Hours']]
        for att in attendances:
            att_data.append([
                att.date.strftime('%d %b %Y'),
                att.status,
                att.time_in.strftime('%H:%M') if att.time_in else 'N/A',
                att.time_out.strftime('%H:%M') if att.time_out else 'N/A',
                f'{att.present_hours}h',
            ])
        
        att_table = Table(att_data, colWidths=[1.2*inch, 1*inch, 1*inch, 1*inch, 0.8*inch])
        att_table.setStyle(TableStyle([
            ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#047857')),
            ('TEXTCOLOR', (0, 0), (-1, 0), colors.white),
            ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
            ('GRID', (0, 0), (-1, -1), 0.5, colors.HexColor('#e5e7eb')),
            ('PADDING', (0, 0), (-1, -1), 6),
            ('ALIGN', (0, 0), (-1, -1), 'CENTER'),
        ]))
        elements.append(att_table)
    
    doc.build(elements)
    pdf = buffer.getvalue()
    buffer.close()
    response.write(pdf)
    
    return response


@login_required
def employee_export_excel(request, pk):
    """Export employee details to Excel"""
    if not EXCEL_AVAILABLE:
        messages.error(request, 'Excel export is not available. Please install openpyxl.')
        return redirect('employee_detail', pk=pk)
    
    employee = get_object_or_404(Employee, pk=pk)
    attendances = employee.attendances.all()[:50]
    
    wb = openpyxl.Workbook()
    
    # Employee Info Sheet
    ws1 = wb.active
    ws1.title = 'Employee Info'
    
    header_fill = PatternFill(start_color='1e40af', end_color='1e40af', fill_type='solid')
    header_font = Font(bold=True, color='FFFFFF')
    label_fill = PatternFill(start_color='f3f4f6', end_color='f3f4f6', fill_type='solid')
    label_font = Font(bold=True)
    
    # Title
    ws1.merge_cells('A1:B1')
    ws1['A1'] = f'Employee Profile: {employee.name}'
    ws1['A1'].font = Font(bold=True, size=14, color='1e40af')
    
    # Personal Info
    ws1['A3'] = 'Personal Information'
    ws1['A3'].font = Font(bold=True, size=12, color='047857')
    
    info_data = [
        ('Employee ID', employee.employee_id),
        ('Full Name', employee.name),
        ('Title', employee.title),
        ('Gender', employee.gender),
        ('Age', f'{employee.age} years'),
        ('Phone', employee.phone or 'N/A'),
        ('Address', employee.address or 'N/A'),
        ('Education', employee.education_level or 'N/A'),
        ('Form Number', employee.form_number or 'N/A'),
        ('Faculty/Dept', employee.faculty or 'N/A'),
        ('Registered', employee.created_at.strftime('%B %d, %Y')),
        ('Last Updated', employee.updated_at.strftime('%B %d, %Y')),
    ]
    
    row = 4
    for label, value in info_data:
        ws1[f'A{row}'] = label
        ws1[f'A{row}'].fill = label_fill
        ws1[f'A{row}'].font = label_font
        ws1[f'B{row}'] = value
        row += 1
    
    ws1.column_dimensions['A'].width = 20
    ws1.column_dimensions['B'].width = 40
    
    # Attendance Sheet
    ws2 = wb.create_sheet('Attendance Records')
    
    headers = ['Date', 'Status', 'Time In', 'Time Out', 'Present Hours', 'Absent Hours', 'Late Time']
    ws2.append(headers)
    
    for cell in ws2[1]:
        cell.fill = header_fill
        cell.font = header_font
        cell.alignment = Alignment(horizontal='center')
    
    for att in attendances:
        ws2.append([
            att.date.strftime('%Y-%m-%d'),
            att.status,
            att.time_in.strftime('%H:%M') if att.time_in else 'N/A',
            att.time_out.strftime('%H:%M') if att.time_out else 'N/A',
            float(att.present_hours),
            float(att.absent_hours),
            float(att.late_time),
        ])
    
    for col in ws2.columns:
        ws2.column_dimensions[col[0].column_letter].width = 15
    
    response = HttpResponse(
        content_type='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet'
    )
    response['Content-Disposition'] = f'attachment; filename="employee_{employee.employee_id}.xlsx"'
    wb.save(response)
    
    return response


# ============= ATTENDANCE VIEWS =============
@login_required
@permission_required('ems.view_attendance_registry', raise_exception=True)
def attendance_list(request):
    """List all attendance records"""
    from django.core.paginator import Paginator, EmptyPage, PageNotAnInteger
    
    attendances = Attendance.objects.select_related('employee').all()
    
    # Filter by date
    date_filter = request.GET.get('date', '')
    if date_filter:
        attendances = attendances.filter(date=date_filter)
    
    # Search by employee name
    search_query = request.GET.get('search', '')
    if search_query:
        attendances = attendances.filter(employee__name__icontains=search_query)
    
    # Filter by employee
    employee_filter = request.GET.get('employee', '')
    if employee_filter:
        attendances = attendances.filter(employee_id=employee_filter)
    
    # Filter by status
    status_filter = request.GET.get('status', '')
    if status_filter:
        attendances = attendances.filter(status=status_filter)
    
    # Calculate stats (before pagination)
    present_count = attendances.filter(status='Present').count()
    late_count = attendances.filter(status='Late').count()
    absent_count = attendances.filter(status='Absent').count()
    
    # Pagination - 60 records per page
    paginator = Paginator(attendances, 60)
    page = request.GET.get('page', 1)
    
    try:
        attendances_page = paginator.page(page)
    except PageNotAnInteger:
        attendances_page = paginator.page(1)
    except EmptyPage:
        attendances_page = paginator.page(paginator.num_pages)
    
    employees = Employee.objects.all()
    
    context = {
        'attendances': attendances_page,
        'employees': employees,
        'search_query': search_query,
        'date_filter': date_filter,
        'employee_filter': employee_filter,
        'status_filter': status_filter,
        'present_count': present_count,
        'late_count': late_count,
        'absent_count': absent_count,
    }
    return render(request, 'ems/attendance_list.html', context)



@login_required
@permission_required('ems.add_attendance', raise_exception=True)
def attendance_create(request):
    """Create new attendance record"""
    if request.method == 'POST':
        form = AttendanceForm(request.POST)
        if form.is_valid():
            try:
                attendance = form.save()
                messages.success(request, f'Attendance for {attendance.employee.name} recorded successfully!')
                return redirect('dashboard')
            except Exception as e:
                # Handle duplicate entry - unique_together constraint
                if 'unique' in str(e).lower() or 'duplicate' in str(e).lower():
                    employee_name = form.cleaned_data.get('employee').name if form.cleaned_data.get('employee') else 'this employee'
                    date = form.cleaned_data.get('date')
                    messages.error(request, f'Attendance for {employee_name} on {date} has already been recorded. You cannot enter attendance twice for the same day.')
                else:
                    messages.error(request, f'Error saving attendance: {str(e)}')
                # Re-render form with errors
                context = {'form': form, 'action': 'Create'}
                return render(request, 'ems/attendance_form.html', context)
    else:
        # Check if employee_id is passed in URL to pre-select
        initial_data = {}
        employee_id = request.GET.get('employee')
        if employee_id:
            initial_data['employee'] = employee_id
            
        form = AttendanceForm(initial=initial_data)
    
    context = {'form': form, 'action': 'Create'}
    return render(request, 'ems/attendance_form.html', context)



@login_required
@permission_required('ems.change_attendance', raise_exception=True)
def attendance_update(request, pk):
    """Update attendance record"""
    attendance = get_object_or_404(Attendance, pk=pk)
    
    if request.method == 'POST':
        form = AttendanceForm(request.POST, instance=attendance)
        if form.is_valid():
            attendance = form.save()
            messages.success(request, f'Attendance for {attendance.employee.name} updated successfully!')
            return redirect('attendance_list')
    else:
        form = AttendanceForm(instance=attendance)
    
    context = {'form': form, 'attendance': attendance, 'action': 'Update'}
    return render(request, 'ems/attendance_form.html', context)


@login_required
@permission_required('ems.delete_attendance', raise_exception=True)
def attendance_delete(request, pk):
    """Delete attendance record"""
    attendance = get_object_or_404(Attendance, pk=pk)
    
    if request.method == 'POST':
        employee_name = attendance.employee.name
        date = attendance.date
        attendance.delete()
        messages.success(request, f'Attendance for {employee_name} on {date} deleted successfully!')
        return redirect('attendance_list')
    
    context = {'attendance': attendance}
    return render(request, 'ems/attendance_confirm_delete.html', context)


@login_required
@permission_required('ems.delete_attendance', raise_exception=True)
def attendance_bulk_delete(request):
    """Delete multiple attendance records at once."""
    if request.method == 'POST':
        attendance_ids = request.POST.getlist('attendance_ids')
        if attendance_ids:
            # Filter valid IDs and delete
            attendances = Attendance.objects.filter(pk__in=attendance_ids)
            count = attendances.count()
            attendances.delete()
            messages.success(request, f'{count} attendance records deleted successfully!')
        else:
            messages.warning(request, 'No records selected for deletion.')
    
    return redirect('attendance_list')


@login_required
def attendance_detail(request, pk):
    """View attendance details"""
    attendance = get_object_or_404(Attendance, pk=pk)
    
    context = {'attendance': attendance}
    return render(request, 'ems/attendance_detail.html', context)


@login_required
def attendance_export_pdf(request, pk):
    """Export attendance record to PDF"""
    if not PDF_AVAILABLE:
        messages.error(request, 'PDF export is not available. Please install reportlab.')
        return redirect('attendance_detail', pk=pk)
    
    attendance = get_object_or_404(Attendance, pk=pk)
    
    response = HttpResponse(content_type='application/pdf')
    response['Content-Disposition'] = f'attachment; filename="attendance_{attendance.employee.employee_id}_{attendance.date}.pdf"'
    
    buffer = BytesIO()
    doc = SimpleDocTemplate(buffer, pagesize=A4)
    elements = []
    
    styles = getSampleStyleSheet()
    title_style = ParagraphStyle(
        'CustomTitle',
        parent=styles['Heading1'],
        fontSize=20,
        textColor=colors.HexColor('#047857'),
        spaceAfter=20,
        alignment=1
    )
    
    section_style = ParagraphStyle(
        'Section',
        parent=styles['Heading2'],
        fontSize=14,
        textColor=colors.HexColor('#1e40af'),
        spaceBefore=20,
        spaceAfter=10
    )
    
    # Title
    elements.append(Paragraph("Attendance Record", title_style))
    elements.append(Spacer(1, 0.3 * inch))
    
    # Employee Information
    elements.append(Paragraph("Employee Information", section_style))
    emp_data = [
        ['Employee Name', attendance.employee.name],
        ['Employee ID', attendance.employee.employee_id],
        ['Title', attendance.employee.title or 'N/A'],
        ['Department', attendance.employee.faculty or 'N/A'],
    ]
    
    emp_table = Table(emp_data, colWidths=[2*inch, 4*inch])
    emp_table.setStyle(TableStyle([
        ('BACKGROUND', (0, 0), (0, -1), colors.HexColor('#f3f4f6')),
        ('FONTNAME', (0, 0), (0, -1), 'Helvetica-Bold'),
        ('GRID', (0, 0), (-1, -1), 0.5, colors.HexColor('#e5e7eb')),
        ('PADDING', (0, 0), (-1, -1), 8),
    ]))
    elements.append(emp_table)
    
    # Attendance Details
    elements.append(Paragraph("Attendance Details", section_style))
    att_data = [
        ['Date', attendance.date.strftime('%B %d, %Y')],
        ['Status', attendance.status],
        ['Time In', attendance.time_in.strftime('%H:%M') if attendance.time_in else 'N/A'],
        ['Time Out', attendance.time_out.strftime('%H:%M') if attendance.time_out else 'N/A'],
        ['Present Hours', f'{attendance.present_hours} hours'],
        ['Absent Hours', f'{attendance.absent_hours} hours'],
        ['Late Time', f'{attendance.late_time} hours'],
    ]
    
    att_table = Table(att_data, colWidths=[2*inch, 4*inch])
    att_table.setStyle(TableStyle([
        ('BACKGROUND', (0, 0), (0, -1), colors.HexColor('#f3f4f6')),
        ('FONTNAME', (0, 0), (0, -1), 'Helvetica-Bold'),
        ('GRID', (0, 0), (-1, -1), 0.5, colors.HexColor('#e5e7eb')),
        ('PADDING', (0, 0), (-1, -1), 8),
    ]))
    elements.append(att_table)
    
    doc.build(elements)
    pdf = buffer.getvalue()
    buffer.close()
    response.write(pdf)
    
    return response


@login_required
def attendance_export_excel(request, pk):
    """Export attendance record to Excel"""
    if not EXCEL_AVAILABLE:
        messages.error(request, 'Excel export is not available. Please install openpyxl.')
        return redirect('attendance_detail', pk=pk)
    
    attendance = get_object_or_404(Attendance, pk=pk)
    
    wb = openpyxl.Workbook()
    ws = wb.active
    ws.title = 'Attendance Record'
    
    header_fill = PatternFill(start_color='047857', end_color='047857', fill_type='solid')
    header_font = Font(bold=True, color='FFFFFF')
    label_fill = PatternFill(start_color='f3f4f6', end_color='f3f4f6', fill_type='solid')
    label_font = Font(bold=True)
    
    # Title
    ws.merge_cells('A1:B1')
    ws['A1'] = 'Attendance Record'
    ws['A1'].font = Font(bold=True, size=16, color='047857')
    
    # Employee Info Header
    ws['A3'] = 'Employee Information'
    ws['A3'].font = Font(bold=True, size=12, color='1e40af')
    
    emp_info = [
        ('Employee Name', attendance.employee.name),
        ('Employee ID', attendance.employee.employee_id),
        ('Title', attendance.employee.title or 'N/A'),
        ('Department', attendance.employee.faculty or 'N/A'),
    ]
    
    row = 4
    for label, value in emp_info:
        ws[f'A{row}'] = label
        ws[f'A{row}'].fill = label_fill
        ws[f'A{row}'].font = label_font
        ws[f'B{row}'] = value
        row += 1
    
    # Attendance Info Header
    row += 1
    ws[f'A{row}'] = 'Attendance Details'
    ws[f'A{row}'].font = Font(bold=True, size=12, color='1e40af')
    row += 1
    
    att_info = [
        ('Date', attendance.date.strftime('%B %d, %Y')),
        ('Status', attendance.status),
        ('Time In', attendance.time_in.strftime('%H:%M') if attendance.time_in else 'N/A'),
        ('Time Out', attendance.time_out.strftime('%H:%M') if attendance.time_out else 'N/A'),
        ('Present Hours', float(attendance.present_hours)),
        ('Absent Hours', float(attendance.absent_hours)),
        ('Late Time (hrs)', float(attendance.late_time)),
    ]
    
    for label, value in att_info:
        ws[f'A{row}'] = label
        ws[f'A{row}'].fill = label_fill
        ws[f'A{row}'].font = label_font
        ws[f'B{row}'] = value
        row += 1
    
    ws.column_dimensions['A'].width = 20
    ws.column_dimensions['B'].width = 30
    
    response = HttpResponse(
        content_type='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet'
    )
    response['Content-Disposition'] = f'attachment; filename="attendance_{attendance.employee.employee_id}_{attendance.date}.xlsx"'
    wb.save(response)
    
    return response








# ============= REPORT VIEWS =============
@login_required
@permission_required('ems.view_reports_permissions', raise_exception=True)
def report_view(request):
    """Generate reports with filtering"""
    form = ReportFilterForm(request.GET or None)
    attendances = Attendance.objects.select_related('employee').all()
    
    # Date helpers for report tabs
    today = timezone.now().date()
    week_start = today - timedelta(days=today.weekday())
    month_start = today.replace(day=1)
    year_start = today.replace(month=1, day=1)
    
    # Apply filters
    if form.is_valid():
        employee = form.cleaned_data.get('employee')
        report_type = form.cleaned_data.get('report_type')
        start_date = form.cleaned_data.get('start_date')
        end_date = form.cleaned_data.get('end_date')
        status = form.cleaned_data.get('status')
        
        if employee:
            attendances = attendances.filter(employee=employee)
        
        if status:
            attendances = attendances.filter(status=status)
        
        if report_type == 'daily':
            if start_date:
                attendances = attendances.filter(date=start_date)
        elif report_type == 'weekly':
            if start_date:
                end = start_date + timedelta(days=7)
                attendances = attendances.filter(date__range=[start_date, end])
        elif report_type == 'monthly':
            if start_date:
                attendances = attendances.filter(date__year=start_date.year, date__month=start_date.month)
        elif report_type == 'yearly':
            if start_date:
                attendances = attendances.filter(date__year=start_date.year)
        else:
            # Custom date range
            if start_date and end_date:
                attendances = attendances.filter(date__range=[start_date, end_date])
            elif start_date:
                attendances = attendances.filter(date__gte=start_date)
            elif end_date:
                attendances = attendances.filter(date__lte=end_date)
    
    # Statistics
    total_records = attendances.count()
    present_count = attendances.filter(status='Present').count()
    late_count = attendances.filter(status='Late').count()
    absent_count = attendances.filter(status='Absent').count()
    
    # Employee statistics
    employee_count = Employee.objects.count()
    male_count = Employee.objects.filter(gender='Male').count()
    female_count = Employee.objects.filter(gender='Female').count()
    
    # Total hours worked
    from django.db.models import Sum
    total_hours = attendances.aggregate(total=Sum('present_hours'))['total'] or 0
    
    # Import Report model and WriteReportForm
    from .models import Report
    from .forms import WriteReportForm
    
    # Get saved reports
    saved_reports = Report.objects.all()[:10]
    
    # Write report form
    write_form = WriteReportForm(initial={'report_date': today})
    
    context = {
        'form': form,
        'write_form': write_form,
        # 'attendances': attendances,  # Removed to avoid raw data display as per user request
        'saved_reports': saved_reports,
        'total_records': total_records,
        'present_count': present_count,
        'late_count': late_count,
        'absent_count': absent_count,
        # Date helpers
        'today': today,
        'week_start': week_start,
        'month_start': month_start,
        'year_start': year_start,
        # Employee stats
        'employee_count': employee_count,
        'male_count': male_count,
        'female_count': female_count,
        'total_hours': int(total_hours),
    }
    
    return render(request, 'ems/report.html', context)


@login_required
@permission_required('ems.add_report', raise_exception=True)
def report_create(request):
    """Create and save a new report"""
    from .models import Report
    from .forms import WriteReportForm
    
    if request.method == 'POST':
        form = WriteReportForm(request.POST)
        if form.is_valid():
            # Create report
            employee = form.cleaned_data.get('employee')
            
            # Base attendance query for stats
            attendances = Attendance.objects.all()
            if employee:
                attendances = attendances.filter(employee=employee)
            
            report = Report(
                title=form.cleaned_data['title'],
                content=form.cleaned_data['content'],
                report_type=form.cleaned_data['report_type'],
                report_date=form.cleaned_data['report_date'],
                employee=employee,
                created_by=request.user,
                total_employees=1 if employee else Employee.objects.count(),
                present_count=attendances.filter(status='Present').count(),
                late_count=attendances.filter(status='Late').count(),
                absent_count=attendances.filter(status='Absent').count(),
            )
            
            # Check if sending
            if 'send' in request.POST:
                report.status = 'sent'
                messages.success(request, f'Report "{report.title}" has been sent successfully!')
            else:
                report.status = 'draft'
                messages.success(request, f'Report "{report.title}" saved as draft.')
            
            report.save()
            return redirect('report')
    
    return redirect('report')


@login_required
def report_detail(request, pk):
    """View report details"""
    from .models import Report
    report = get_object_or_404(Report, pk=pk)
    context = {'report': report}
    return render(request, 'ems/report_detail.html', context)


@login_required
@permission_required('ems.change_report', raise_exception=True)
def report_edit(request, pk):
    """Edit a report"""
    from .models import Report
    from .forms import WriteReportForm
    
    report = get_object_or_404(Report, pk=pk)
    
    if request.method == 'POST':
        form = WriteReportForm(request.POST)
        if form.is_valid():
            report.title = form.cleaned_data['title']
            report.content = form.cleaned_data['content']
            report.report_type = form.cleaned_data['report_type']
            report.report_date = form.cleaned_data['report_date']
            
            # Update employee and recalculate stats
            employee = form.cleaned_data.get('employee')
            report.employee = employee
            
            attendances = Attendance.objects.all()
            if employee:
                attendances = attendances.filter(employee=employee)
                report.total_employees = 1
            else:
                report.total_employees = Employee.objects.count()
                
            report.present_count = attendances.filter(status='Present').count()
            report.late_count = attendances.filter(status='Late').count()
            report.absent_count = attendances.filter(status='Absent').count()
            
            if 'send' in request.POST:
                report.status = 'sent'
                messages.success(request, f'Report "{report.title}" has been sent!')
            else:
                messages.success(request, f'Report "{report.title}" updated.')
            
            report.save()
            return redirect('report')
    else:
        form = WriteReportForm(initial={
            'title': report.title,
            'content': report.content,
            'report_type': report.report_type,
            'report_date': report.report_date,
            'employee': report.employee,
        })
    
    context = {'form': form, 'report': report}
    return render(request, 'ems/report_edit.html', context)


@login_required
@permission_required('ems.delete_report', raise_exception=True)
def report_delete(request, pk):
    """Delete a report"""
    from .models import Report
    report = get_object_or_404(Report, pk=pk)
    
    if request.method == 'POST':
        title = report.title
        report.delete()
        messages.success(request, f'Report "{title}" deleted successfully.')
        return redirect('report')
    
    context = {'report': report}
    return render(request, 'ems/report_confirm_delete.html', context)


# ============= EXPORT VIEWS =============
@login_required
def export_pdf(request):
    """Export report to PDF"""
    if not PDF_AVAILABLE:
        messages.error(request, 'PDF export is not available. Please install reportlab.')
        return redirect('report')
    
    # Get filtered data (reuse report logic)
    form = ReportFilterForm(request.GET or None)
    attendances = Attendance.objects.select_related('employee').all()
    
    if form.is_valid():
        employee = form.cleaned_data.get('employee')
        start_date = form.cleaned_data.get('start_date')
        end_date = form.cleaned_data.get('end_date')
        status = form.cleaned_data.get('status')
        
        if employee:
            attendances = attendances.filter(employee=employee)
        if status:
            attendances = attendances.filter(status=status)
        if start_date and end_date:
            attendances = attendances.filter(date__range=[start_date, end_date])
    
    # Create PDF
    response = HttpResponse(content_type='application/pdf')
    response['Content-Disposition'] = f'attachment; filename="attendance_report_{timezone.now().date()}.pdf"'
    
    buffer = BytesIO()
    doc = SimpleDocTemplate(buffer, pagesize=A4)
    elements = []
    
    # Styles
    styles = getSampleStyleSheet()
    title_style = ParagraphStyle(
        'CustomTitle',
        parent=styles['Heading1'],
        fontSize=24,
        textColor=colors.HexColor('#1a237e'),
        spaceAfter=30,
        alignment=1  # Center
    )
    
    # Title
    title = Paragraph("Attendance Report", title_style)
    elements.append(title)
    elements.append(Spacer(1, 0.3 * inch))
    
    # Table data
    data = [['Employee', 'Date', 'Status', 'Time In', 'Time Out', 'Present Hours', 'Absent Hours', 'Late (hrs)']]
    
    for att in attendances:
        data.append([
            att.employee.name,
            str(att.date),
            att.status,
            str(att.time_in) if att.time_in else 'N/A',
            str(att.time_out) if att.time_out else 'N/A',
            str(att.present_hours),
            str(att.absent_hours),
            str(att.late_time),
        ])
    
    # Create table
    table = Table(data)
    table.setStyle(TableStyle([
        ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#1a237e')),
        ('TEXTCOLOR', (0, 0), (-1, 0), colors.whitesmoke),
        ('ALIGN', (0, 0), (-1, -1), 'CENTER'),
        ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
        ('FONTSIZE', (0, 0), (-1, 0), 12),
        ('BOTTOMPADDING', (0, 0), (-1, 0), 12),
        ('BACKGROUND', (0, 1), (-1, -1), colors.beige),
        ('GRID', (0, 0), (-1, -1), 1, colors.black),
        ('FONTSIZE', (0, 1), (-1, -1), 9),
    ]))
    
    elements.append(table)
    doc.build(elements)
    
    pdf = buffer.getvalue()
    buffer.close()
    response.write(pdf)
    
    return response


@login_required
def export_excel(request):
    """Export report to Excel"""
    if not EXCEL_AVAILABLE:
        messages.error(request, 'Excel export is not available. Please install openpyxl.')
        return redirect('report')
    
    # Get filtered data
    form = ReportFilterForm(request.GET or None)
    attendances = Attendance.objects.select_related('employee').all()
    
    if form.is_valid():
        employee = form.cleaned_data.get('employee')
        start_date = form.cleaned_data.get('start_date')
        end_date = form.cleaned_data.get('end_date')
        status = form.cleaned_data.get('status')
        
        if employee:
            attendances = attendances.filter(employee=employee)
        if status:
            attendances = attendances.filter(status=status)
        if start_date and end_date:
            attendances = attendances.filter(date__range=[start_date, end_date])
    
    # Create workbook
    wb = openpyxl.Workbook()
    ws = wb.active
    ws.title = 'Attendance Report'
    
    # Headers
    headers = ['Employee Name', 'Employee ID', 'Date', 'Status', 'Time In', 'Time Out', 
               'Present Hours', 'Absent Hours', 'Late Time (hrs)']
    ws.append(headers)
    
    # Style headers
    header_fill = PatternFill(start_color='1a237e', end_color='1a237e', fill_type='solid')
    header_font = Font(bold=True, color='FFFFFF')
    
    for cell in ws[1]:
        cell.fill = header_fill
        cell.font = header_font
        cell.alignment = Alignment(horizontal='center', vertical='center')
    
    # Data
    for att in attendances:
        ws.append([
            att.employee.name,
            att.employee.employee_id,
            att.date.strftime('%Y-%m-%d'),
            att.status,
            att.time_in.strftime('%H:%M') if att.time_in else 'N/A',
            att.time_out.strftime('%H:%M') if att.time_out else 'N/A',
            float(att.present_hours),
            float(att.absent_hours),
            float(att.late_time),
        ])
    
    # Adjust column widths
    for column in ws.columns:
        max_length = 0
        column_letter = column[0].column_letter
        for cell in column:
            try:
                if len(str(cell.value)) > max_length:
                    max_length = len(cell.value)
            except:
                pass
        adjusted_width = min(max_length + 2, 50)
        ws.column_dimensions[column_letter].width = adjusted_width
    
    # Save to response
    response = HttpResponse(
        content_type='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet'
    )
    response['Content-Disposition'] = f'attachment; filename="attendance_report_{timezone.now().date()}.xlsx"'
    wb.save(response)
    
    return response


# ============= PROFILE VIEWS =============
@login_required
def profile_view(request):
    """View and edit user profile"""
    profile, created = Profile.objects.get_or_create(user=request.user)
    
    if request.method == 'POST':
        form = ProfileForm(request.POST, request.FILES, instance=profile, user=request.user)
        if form.is_valid():
            profile = form.save()
            
            # Update user email
            email = form.cleaned_data.get('email')
            if email:
                request.user.email = email
                request.user.save()
            
            messages.success(request, 'Profile updated successfully!')
            return redirect('profile')
    else:
        form = ProfileForm(instance=profile, user=request.user)
    
    context = {
        'form': form,
        'profile': profile,
    }
    return render(request, 'ems/profile.html', context)


# ============= AJAX/API VIEWS =============
@login_required
def get_employee_info(request, pk):
    """Get employee information (AJAX)"""
    employee = get_object_or_404(Employee, pk=pk)
    data = {
        'name': employee.name,
        'employee_id': employee.employee_id,
        'title': employee.title,
        'image_url': employee.image.url if employee.image else None,
    }
    return JsonResponse(data)


# ============= WEEKLY ATTENDANCE TRACKING =============
@login_required
@permission_required('ems.view_attendance_weekly', raise_exception=True)
def weekly_attendance_view(request):
    """
    Weekly attendance tracking page showing all employees with attendance records.
    """
    from datetime import datetime, timedelta
    from django.utils import timezone
    
    today = timezone.now().date()
    
    # Get week_offset from query params
    try:
        week_offset = int(request.GET.get('week_offset', 0))
    except ValueError:
        week_offset = 0
    
    # Calculate week start (Monday)
    base_date = today + timedelta(weeks=week_offset)
    week_start = base_date - timedelta(days=base_date.weekday())
    week_end = week_start + timedelta(days=6)
    
    # Generate all 7 days of the week
    week_days = [week_start + timedelta(days=i) for i in range(7)]
    
    # Get employees who have attendance in this week
    employees = Employee.objects.filter(
        attendances__date__range=[week_start, week_end]
    ).distinct().order_by('name')
    
    # Build attendance data structure
    attendance_data = []
    
    for employee in employees:
        # Get attendance records for this employee in this week
        records = Attendance.objects.filter(
            employee=employee,
            date__range=[week_start, week_end]
        ).order_by('date')
        
        # Create a dict for quick lookup by date
        records_by_date = {record.date: record for record in records}
        
        # Calculate weekly stats
        present_count = records.filter(status='Present').count()
        late_count = records.filter(status='Late').count()
        absent_count = records.filter(status='Absent').count()
        
        attendance_data.append({
            'employee': employee,
            'records_by_date': records_by_date,
            'present_count': present_count,
            'late_count': late_count,
            'absent_count': absent_count,
        })
    
    context = {
        'attendance_data': attendance_data,
        'week_days': week_days,
        'week_start': week_start,
        'week_end': week_end,
        'week_offset': week_offset,
        'current_year': week_start.year,
    }
    
    return render(request, 'ems/weekly_attendance.html', context)


@login_required
@permission_required('ems.view_attendance_weekly', raise_exception=True)
def employee_weekly_detail(request, pk):
    """
    Detailed weekly attendance view for a specific employee.
    """
    from datetime import datetime, timedelta
    from django.utils import timezone
    
    employee = get_object_or_404(Employee, pk=pk)
    today = timezone.now().date()
    
    # Get week_offset from query params
    try:
        week_offset = int(request.GET.get('week_offset', 0))
    except ValueError:
        week_offset = 0
    
    # Calculate week start (Monday)
    base_date = today + timedelta(weeks=week_offset)
    week_start = base_date - timedelta(days=base_date.weekday())
    week_end = week_start + timedelta(days=6)
    
    # Generate all 7 days of the week
    week_days = [week_start + timedelta(days=i) for i in range(7)]
    
    # Get attendance records for this employee in this week
    records = Attendance.objects.filter(
        employee=employee,
        date__range=[week_start, week_end]
    ).order_by('date')
    
    # Create dict for template lookup
    records_by_date = {record.date: record for record in records}
    
    # Calculate stats
    present_count = records.filter(status='Present').count()
    late_count = records.filter(status='Late').count()
    absent_count = records.filter(status='Absent').count()
    total_hours = sum(record.present_hours for record in records if record.present_hours)
    
    context = {
        'employee': employee,
        'week_days': week_days,
        'records_by_date': records_by_date,
        'week_start': week_start,
        'week_end': week_end,
        'week_offset': week_offset,
        'current_year': week_start.year,
        'present_count': present_count,
        'late_count': late_count,
        'absent_count': absent_count,
        'total_hours': total_hours,
    }
    
    return render(request, 'ems/employee_weekly_detail.html', context)


# ============= MONTHLY ATTENDANCE TRACKING =============
@login_required
@permission_required('ems.view_attendance_monthly', raise_exception=True)
def monthly_attendance_view(request):
    """
    Monthly attendance tracking page showing all employees with attendance records.
    """
    from datetime import datetime, timedelta
    from django.utils import timezone
    import calendar as cal
    
    today = timezone.now().date()
    
    # Get month_offset from query params
    try:
        month_offset = int(request.GET.get('month_offset', 0))
    except ValueError:
        month_offset = 0
    
    # Calculate target month
    year = today.year
    month = today.month + month_offset
    
    # Handle month overflow/underflow
    while month > 12:
        month -= 12
        year += 1
    while month < 1:
        month += 12
        year -= 1
    
    # Get first and last day of month
    first_day = datetime(year, month, 1).date()
    last_day_num = cal.monthrange(year, month)[1]
    last_day = datetime(year, month, last_day_num).date()
    
    # Generate all days in the month
    month_days = [first_day + timedelta(days=i) for i in range(last_day_num)]
    
    # Get employees who have attendance in this month
    employees = Employee.objects.filter(
        attendances__date__range=[first_day, last_day]
    ).distinct().order_by('name')
    
    # Build attendance data structure
    attendance_data = []
    
    for employee in employees:
        # Get attendance records for this employee in this month
        records = Attendance.objects.filter(
            employee=employee,
            date__range=[first_day, last_day]
        ).order_by('date')
        
        # Create a dict for quick lookup by date
        records_by_date = {record.date: record for record in records}
        
        # Calculate monthly stats
        present_count = records.filter(status='Present').count()
        late_count = records.filter(status='Late').count()
        absent_count = records.filter(status='Absent').count()
        total_hours = sum(record.present_hours for record in records if record.present_hours)
        
        attendance_data.append({
            'employee': employee,
            'records_by_date': records_by_date,
            'present_count': present_count,
            'late_count': late_count,
            'absent_count': absent_count,
            'total_hours': total_hours,
        })
    
    month_name = cal.month_name[month]
    
    context = {
        'attendance_data': attendance_data,
        'month_days': month_days,
        'month_name': month_name,
        'month': month,
        'year': year,
        'month_offset': month_offset,
        'first_day': first_day,
        'last_day': last_day,
    }
    
    return render(request, 'ems/monthly_attendance.html', context)


@login_required
@permission_required('ems.view_attendance_monthly', raise_exception=True)
def employee_monthly_detail(request, pk):
    """
    Detailed monthly attendance view for a specific employee.
    """
    from datetime import datetime, timedelta
    from django.utils import timezone
    import calendar as cal
    
    employee = get_object_or_404(Employee, pk=pk)
    today = timezone.now().date()
    
    # Get month_offset from query params
    try:
        month_offset = int(request.GET.get('month_offset', 0))
    except ValueError:
        month_offset = 0
    
    # Calculate target month
    year = today.year
    month = today.month + month_offset
    
    # Handle month overflow/underflow
    while month > 12:
        month -= 12
        year += 1
    while month < 1:
        month += 12
        year -= 1
    
    # Get first and last day of month
    first_day = datetime(year, month, 1).date()
    last_day_num = cal.monthrange(year, month)[1]
    last_day = datetime(year, month, last_day_num).date()
    
    # Generate all days in the month
    month_days = [first_day + timedelta(days=i) for i in range(last_day_num)]
    
    # Get attendance records for this employee in this month
    records = Attendance.objects.filter(
        employee=employee,
        date__range=[first_day, last_day]
    ).order_by('date')
    
    # Create dict for template lookup
    records_by_date = {record.date: record for record in records}
    
    # Calculate stats
    present_count = records.filter(status='Present').count()
    late_count = records.filter(status='Late').count()
    absent_count = records.filter(status='Absent').count()
    total_hours = sum(record.present_hours for record in records if record.present_hours)
    
    month_name = cal.month_name[month]
    
    context = {
        'employee': employee,
        'month_days': month_days,
        'records_by_date': records_by_date,
        'month_name': month_name,
        'month': month,
        'year': year,
        'month_offset': month_offset,
        'first_day': first_day,
        'last_day': last_day,
        'present_count': present_count,
        'late_count': late_count,
        'absent_count': absent_count,
        'total_hours': total_hours,
    }
    
    return render(request, 'ems/employee_monthly_detail.html', context)


# ============= YEARLY ATTENDANCE TRACKING =============
@login_required
@permission_required('ems.view_attendance_yearly', raise_exception=True)
def yearly_attendance_view(request):
    """
    Yearly attendance tracking page showing all employees with attendance across all months.
    """
    from datetime import datetime
    from django.utils import timezone
    import calendar as cal
    
    today = timezone.now().date()
    
    # Get year_offset from query params
    try:
        year_offset = int(request.GET.get('year_offset', 0))
    except ValueError:
        year_offset = 0
    
    # Calculate target year
    year = today.year + year_offset
    
    # Get all 12 months
    months = list(range(1, 13))
    month_names = [cal.month_abbr[m] for m in months]
    
    # Get first and last day of year
    first_day = datetime(year, 1, 1).date()
    last_day = datetime(year, 12, 31).date()
    
    # Get employees who have attendance in this year
    employees = Employee.objects.filter(
        attendances__date__range=[first_day, last_day]
    ).distinct().order_by('name')
    
    # Build attendance data structure
    attendance_data = []
    
    for employee in employees:
        # Get attendance records for this employee in this year
        records = Attendance.objects.filter(
            employee=employee,
            date__range=[first_day, last_day]
        )
        
        # Calculate monthly breakdown
        monthly_stats = []
        yearly_present = 0
        yearly_late = 0
        yearly_absent = 0
        
        for month in months:
            month_records = records.filter(date__month=month)
            present = month_records.filter(status='Present').count()
            late = month_records.filter(status='Late').count()
            absent = month_records.filter(status='Absent').count()
            
            monthly_stats.append({
                'present': present,
                'late': late,
                'absent': absent,
                'total': present + late + absent
            })
            
            yearly_present += present
            yearly_late += late
            yearly_absent += absent
        
        attendance_data.append({
            'employee': employee,
            'monthly_stats': monthly_stats,
            'yearly_present': yearly_present,
            'yearly_late': yearly_late,
            'yearly_absent': yearly_absent,
            'yearly_total': yearly_present + yearly_late + yearly_absent,
        })
    
    context = {
        'attendance_data': attendance_data,
        'months': months,
        'month_names': month_names,
        'year': year,
        'year_offset': year_offset,
        'first_day': first_day,
        'last_day': last_day,
    }
    
    return render(request, 'ems/yearly_attendance.html', context)


@login_required
@permission_required('ems.view_attendance_yearly', raise_exception=True)
def employee_yearly_detail(request, pk):
    """
    Detailed yearly attendance view for a specific employee.
    """
    from datetime import datetime
    from django.utils import timezone
    import calendar as cal
    
    employee = get_object_or_404(Employee, pk=pk)
    today = timezone.now().date()
    
    # Get year_offset from query params
    try:
        year_offset = int(request.GET.get('year_offset', 0))
    except ValueError:
        year_offset = 0
    
    # Calculate target year
    year = today.year + year_offset
    
    # Get first and last day of year
    first_day = datetime(year, 1, 1).date()
    last_day = datetime(year, 12, 31).date()
    
    # Get all attendance records for this employee in this year
    records = Attendance.objects.filter(
        employee=employee,
        date__range=[first_day, last_day]
    ).order_by('date')
    
    # Calculate yearly stats
    present_count = records.filter(status='Present').count()
    late_count = records.filter(status='Late').count()
    absent_count = records.filter(status='Absent').count()
    total_hours = sum(record.present_hours for record in records if record.present_hours)
    
    # Calculate monthly breakdown
    months = list(range(1, 13))
    monthly_breakdown = []
    
    for month in months:
        month_records = records.filter(date__month=month)
        month_present = month_records.filter(status='Present').count()
        month_late = month_records.filter(status='Late').count()
        month_absent = month_records.filter(status='Absent').count()
        month_hours = sum(r.present_hours for r in month_records if r.present_hours)
        
        monthly_breakdown.append({
            'month': month,
            'month_name': cal.month_name[month],
            'present': month_present,
            'late': month_late,
            'absent': month_absent,
            'total': month_present + month_late + month_absent,
            'hours': month_hours,
        })
    
    context = {
        'employee': employee,
        'year': year,
        'year_offset': year_offset,
        'first_day': first_day,
        'last_day': last_day,
        'present_count': present_count,
        'late_count': late_count,
        'absent_count': absent_count,
        'total_hours': total_hours,
        'monthly_breakdown': monthly_breakdown,
        'total_records': present_count + late_count + absent_count,
    }
    
    return render(request, 'ems/employee_yearly_detail.html', context)



# ============= USER MANAGEMENT VIEWS =============

def is_admin(user):
    return user.is_superuser or user.is_staff

@login_required
@permission_required('ems.view_user_management', raise_exception=True)
def user_list(request):
    """List all system users"""
    users = User.objects.all().order_by('-is_superuser', '-is_staff', 'username')
    
    # Simple search
    search = request.GET.get('search', '')
    if search:
        users = users.filter(
            Q(username__icontains=search) | 
            Q(email__icontains=search)
        )
        
    context = {
        'users': users,
        'search': search,
    }
    return render(request, 'ems/user_list.html', context)

@login_required
@permission_required('ems.manage_user_management', raise_exception=True)
def user_create(request):
    """Create a new system user"""
    if request.method == 'POST':
        form = UserCreateForm(request.POST)
        if form.is_valid():
            user = form.save()
            messages.success(request, f'User {user.username} has been created successfully!')
            return redirect('user_list')
    else:
        form = UserCreateForm()
    
    context = {
        'form': form,
        'title': 'Create New User',
        'button_text': 'Create User',
        'permission_modules': [
            ('employee', 'Employee'),
            ('attendance', 'Attendance'),
            ('attendance_weekly', 'Attendance (Weekly)'),
            ('attendance_monthly', 'Attendance (Monthly)'),
            ('attendance_yearly', 'Attendance (Yearly)'),
            ('reports', 'Reports'),
            ('profile', 'Profile'),
        ],
        'permission_actions': ['Add', 'View', 'Edit', 'Delete'],
    }
    return render(request, 'ems/user_form.html', context)

@login_required
@permission_required('ems.edit_user_management', raise_exception=True)
def user_update(request, pk):
    """Update user details (username, email, status)"""
    user = get_object_or_404(User, pk=pk)
    
    # Prevent editing superuser if not a superuser
    if user.is_superuser and not request.user.is_superuser:
        messages.error(request, "You don't have permission to edit a superuser.")
        return redirect('user_list')

    if request.method == 'POST':
        form = UserUpdateForm(request.POST, instance=user)
        if form.is_valid():
            form.save()
            messages.success(request, f'User {user.username} updated successfully!')
            return redirect('user_list')
    else:
        form = UserUpdateForm(instance=user)
    
    context = {
        'form': form,
        'user_obj': user,
        'title': f'Edit User: {user.username}',
        'button_text': 'Update User'
    }
    return render(request, 'ems/user_form.html', context)

@login_required
@permission_required('ems.edit_user_management', raise_exception=True)
def user_password_change(request, pk):
    """Admin feature to change any user's password"""
    user = get_object_or_404(User, pk=pk)
    
    # Prevent changing superuser password if not a superuser
    if user.is_superuser and not request.user.is_superuser:
        messages.error(request, "You don't have permission to change a superuser's password.")
        return redirect('user_list')

    if request.method == 'POST':
        from django.contrib.auth.forms import SetPasswordForm
        form = SetPasswordForm(user, request.POST)
        if form.is_valid():
            form.save()
            messages.success(request, f'Password for {user.username} changed successfully!')
            return redirect('user_list')
    else:
        from django.contrib.auth.forms import SetPasswordForm
        form = SetPasswordForm(user)
    
    context = {
        'form': form,
        'user_obj': user,
        'title': f'Change Password for {user.username}'
    }
    return render(request, 'ems/user_password_change.html', context)

@login_required
@permission_required('ems.delete_user_management', raise_exception=True)
def user_delete(request, pk):
    """Delete a system user"""
    user_to_delete = get_object_or_404(User, pk=pk)
    
    # Don't allow deleting yourself
    if user_to_delete == request.user:
        messages.error(request, "You cannot delete your own account.")
        return redirect('user_list')
        
    # Prevent deleting superuser if not a superuser
    if user_to_delete.is_superuser and not request.user.is_superuser:
        messages.error(request, "You don't have permission to delete a superuser.")
        return redirect('user_list')

    if request.method == 'POST':
        username = user_to_delete.username
        user_to_delete.delete()
        messages.success(request, f'User {username} deleted successfully!')
        return redirect('user_list')
    
    return render(request, 'ems/user_confirm_delete.html', {'user_obj': user_to_delete})


@login_required
@permission_required('ems.edit_user_management', raise_exception=True)
def user_permissions(request, pk):
    """Manage specific permissions for a user (Role assignment + Action overrides)"""
    user_obj = get_object_or_404(User, pk=pk)
    user_role, created = UserRole.objects.get_or_create(user=user_obj)
    
    if request.method == 'POST':
        role_id = request.POST.get('role')
        if role_id:
            user_role.role = get_object_or_404(Role, pk=role_id)
        else:
            user_role.role = None
            
        user_role.can_print_override = request.POST.get('can_print') == 'on'
        user_role.can_export_pdf_override = request.POST.get('can_pdf') == 'on'
        user_role.can_export_excel_override = request.POST.get('can_excel') == 'on'
        user_role.can_download_override = request.POST.get('can_download') == 'on'
        
        user_role.save()
        messages.success(request, f"Permissions for {user_obj.username} updated successfully!")
        return redirect('user_list')

    roles = Role.objects.filter(is_active=True)
    
    # Permission options as requested by user
    permission_levels = [
        ('no_access', 'No access (nothing allowed)'),
        ('view_only', 'View only'),
        ('view_edit', 'View & Edit only'),
        ('view_delete', 'View & Delete only'),
        ('view_add_edit_delete', 'View, Add, Edit & Delete'),
        ('full_access', 'Full access (all permissions allowed)'),
    ]
    
    context = {
        'user_obj': user_obj,
        'user_role': user_role,
        'roles': roles,
        'permission_levels': permission_levels,
        'title': f'Permissions: {user_obj.username}'
    }
    return render(request, 'ems/user_permissions.html', context)


# ============= ROLE MANAGEMENT VIEWS =============
from .models import Role, ModulePermission, UserRole
from .forms import RoleForm, ModulePermissionForm

@login_required
def role_list(request):
    """List all roles"""
    # Only superuser or users with role_management access can view roles
    if not request.user.is_superuser:
        try:
            user_role = request.user.user_role
            if not user_role.can_view('role_management'):
                messages.error(request, "You don't have permission to view roles.")
                return redirect('dashboard')
        except UserRole.DoesNotExist:
            messages.error(request, "You don't have permission to view roles.")
            return redirect('dashboard')
    
    roles = Role.objects.all().prefetch_related('module_permissions', 'users')
    
    # Search functionality
    search = request.GET.get('search', '')
    if search:
        roles = roles.filter(
            Q(name__icontains=search) | 
            Q(description__icontains=search)
        )
    
    context = {
        'roles': roles,
        'search': search,
    }
    return render(request, 'ems/role_list.html', context)


@login_required
def role_create(request):
    """Create a new role"""
    # Only superuser or users with full role_management access can create roles
    if not request.user.is_superuser:
        try:
            user_role = request.user.user_role
            if not user_role.can_add('role_management'):
                messages.error(request, "You don't have permission to create roles.")
                return redirect('role_list')
        except UserRole.DoesNotExist:
            messages.error(request, "You don't have permission to create roles.")
            return redirect('dashboard')
    
    if request.method == 'POST':
        form = RoleForm(request.POST)
        if form.is_valid():
            role = form.save()
            messages.success(request, f'Role "{role.name}" created successfully!')
            return redirect('role_permissions', pk=role.pk)
    else:
        form = RoleForm()
    
    context = {
        'form': form,
        'title': 'Create New Role',
        'button_text': 'Create Role',
    }
    return render(request, 'ems/role_form.html', context)


@login_required
def role_update(request, pk):
    """Update an existing role"""
    role = get_object_or_404(Role, pk=pk)
    
    # Permission check
    if not request.user.is_superuser:
        try:
            user_role = request.user.user_role
            if not user_role.can_edit('role_management'):
                messages.error(request, "You don't have permission to edit roles.")
                return redirect('role_list')
        except UserRole.DoesNotExist:
            messages.error(request, "You don't have permission to edit roles.")
            return redirect('dashboard')
    
    if request.method == 'POST':
        form = RoleForm(request.POST, instance=role)
        if form.is_valid():
            form.save()
            messages.success(request, f'Role "{role.name}" updated successfully!')
            return redirect('role_list')
    else:
        form = RoleForm(instance=role)
    
    context = {
        'form': form,
        'role': role,
        'title': f'Edit Role: {role.name}',
        'button_text': 'Update Role',
    }
    return render(request, 'ems/role_form.html', context)


@login_required
def role_delete(request, pk):
    """Delete a role"""
    role = get_object_or_404(Role, pk=pk)
    
    # Permission check
    if not request.user.is_superuser:
        try:
            user_role = request.user.user_role
            if not user_role.can_delete('role_management'):
                messages.error(request, "You don't have permission to delete roles.")
                return redirect('role_list')
        except UserRole.DoesNotExist:
            messages.error(request, "You don't have permission to delete roles.")
            return redirect('dashboard')
    
    if request.method == 'POST':
        name = role.name
        role.delete()
        messages.success(request, f'Role "{name}" deleted successfully!')
        return redirect('role_list')
    
    context = {'role': role}
    return render(request, 'ems/role_confirm_delete.html', context)


@login_required
def role_permissions(request, pk):
    """Configure module permissions for a role"""
    role = get_object_or_404(Role, pk=pk)
    
    # Permission check
    if not request.user.is_superuser:
        try:
            user_role = request.user.user_role
            if not user_role.can_edit('role_management'):
                messages.error(request, "You don't have permission to edit role permissions.")
                return redirect('role_list')
        except UserRole.DoesNotExist:
            messages.error(request, "You don't have permission to edit role permissions.")
            return redirect('dashboard')
    
    # Get all module choices
    module_choices = ModulePermission.MODULE_CHOICES
    permission_choices = ModulePermission.PERMISSION_CHOICES
    
    # Get existing permissions for this role
    existing_permissions = {perm.module: perm for perm in role.module_permissions.all()}
    
    if request.method == 'POST':
        # Process form data for each module
        for module_code, module_name in module_choices:
            permission_level = request.POST.get(f'perm_{module_code}', 'no_access')
            can_download = request.POST.get(f'download_{module_code}') == 'on'
            can_print = request.POST.get(f'print_{module_code}') == 'on'
            can_export_excel = request.POST.get(f'excel_{module_code}') == 'on'
            can_export_pdf = request.POST.get(f'pdf_{module_code}') == 'on'
            
            # Get or create the permission
            perm, created = ModulePermission.objects.get_or_create(
                role=role,
                module=module_code,
                defaults={
                    'permission_level': permission_level,
                    'can_download': can_download,
                    'can_print': can_print,
                    'can_export_excel': can_export_excel,
                    'can_export_pdf': can_export_pdf,
                }
            )
            
            if not created:
                perm.permission_level = permission_level
                perm.can_download = can_download
                perm.can_print = can_print
                perm.can_export_excel = can_export_excel
                perm.can_export_pdf = can_export_pdf
                perm.save()
        
        messages.success(request, f'Permissions for "{role.name}" updated successfully!')
        return redirect('role_list')
    
    # Build permission data for template
    permissions_data = []
    for module_code, module_name in module_choices:
        if module_code in existing_permissions:
            perm = existing_permissions[module_code]
            permissions_data.append({
                'module_code': module_code,
                'module_name': module_name,
                'permission_level': perm.permission_level,
                'can_download': perm.can_download,
                'can_print': perm.can_print,
                'can_export_excel': perm.can_export_excel,
                'can_export_pdf': perm.can_export_pdf,
            })
        else:
            permissions_data.append({
                'module_code': module_code,
                'module_name': module_name,
                'permission_level': 'no_access',
                'can_download': True,
                'can_print': True,
                'can_export_excel': True,
                'can_export_pdf': True,
            })
    
    context = {
        'role': role,
        'permissions_data': permissions_data,
        'permission_choices': permission_choices,
    }
    return render(request, 'ems/role_permissions.html', context)

