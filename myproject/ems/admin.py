from django.contrib import admin
from .models import Employee, Attendance, Profile


@admin.register(Employee)
class EmployeeAdmin(admin.ModelAdmin):
    list_display = ['form_number', 'name', 'employee_id', 'title', 'gender', 'age', 'education_level', 'created_at']
    list_filter = ['gender', 'education_level', 'created_at']
    search_fields = ['name', 'employee_id', 'title', 'form_number']
    readonly_fields = ['created_at', 'updated_at']
    
    fieldsets = (
        ('Basic Information', {
            'fields': ('form_number', 'name', 'employee_id', 'title')
        }),
        ('Personal Details', {
            'fields': ('phone', 'gender', 'age', 'education_level', 'faculty', 'address', 'image')
        }),
        ('Timestamps', {
            'fields': ('created_at', 'updated_at'),
            'classes': ('collapse',)
        }),
    )


@admin.register(Attendance)
class AttendanceAdmin(admin.ModelAdmin):
    list_display = ['employee', 'date', 'status', 'time_in', 'time_out', 'present_hours', 'absent_hours', 'late_time']
    list_filter = ['status', 'date', 'created_at']
    search_fields = ['employee__name', 'employee__employee_id']
    readonly_fields = ['created_at', 'updated_at']
    autocomplete_fields = ['employee']
    
    fieldsets = (
        ('Attendance Information', {
            'fields': ('employee', 'date', 'status')
        }),
        ('Time Details', {
            'fields': ('time_in', 'time_out')
        }),
        ('Calculated Hours', {
            'fields': ('present_hours', 'absent_hours', 'late_time'),
            'classes': ('collapse',)
        }),
        ('Additional', {
            'fields': ('notes', 'created_at', 'updated_at'),
            'classes': ('collapse',)
        }),
    )


@admin.register(Profile)
class ProfileAdmin(admin.ModelAdmin):
    list_display = ['user', 'employee', 'created_at']
    search_fields = ['user__username', 'employee__name']
    readonly_fields = ['created_at', 'updated_at']
