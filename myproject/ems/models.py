from django.db import models
from django.core.validators import RegexValidator
from datetime import datetime, time, timedelta

class Employee(models.Model):
    GENDER_CHOICES = [
        ('Male', 'Male'),
        ('Female', 'Female'),
    ]
    
    EDUCATION_CHOICES = [
        ('High School', 'High School'),
        ('Diploma', 'Diploma'),
        ('Bachelor', 'Bachelor'),
        ('Master', 'Master'),
        ('PhD', 'PhD'),
    ]
    
    form_number = models.CharField(max_length=50, unique=True, verbose_name="Form Number")
    name = models.CharField(max_length=200, verbose_name="Full Name")
    employee_id = models.CharField(max_length=50, unique=True, verbose_name="Employee ID")
    title = models.CharField(max_length=100, verbose_name="Job Title")
    phone = models.CharField(max_length=15, verbose_name="Phone Number", 
                            validators=[RegexValidator(r'^\+?1?\d{9,15}$')])
    gender = models.CharField(max_length=10, choices=GENDER_CHOICES)
    age = models.IntegerField(verbose_name="Age")
    education_level = models.CharField(max_length=50, choices=EDUCATION_CHOICES, verbose_name="Education Level")
    faculty = models.CharField(max_length=200, verbose_name="Faculty/Department")
    address = models.TextField(verbose_name="Address")
    image = models.ImageField(upload_to='employees/', blank=True, null=True, verbose_name="Profile Image")
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        ordering = ['-created_at']
        verbose_name = "Employee"
        verbose_name_plural = "Employees"
        permissions = [
            ("view_employee_registry", "Can view employee registry"),
            ("edit_employee_registry", "Can edit employee registry"),
            ("delete_employee_registry", "Can delete employee registry"),
            ("manage_employee_registry", "Can fully manage employee registry"),
        ]
    
    def __str__(self):
        return f"{self.name} ({self.employee_id})"


class Attendance(models.Model):
    STATUS_CHOICES = [
        ('Present', 'Present'),
        ('Late', 'Late'),
        ('Absent', 'Absent'),
    ]
    
    employee = models.ForeignKey(Employee, on_delete=models.CASCADE, related_name='attendances')
    date = models.DateField(verbose_name="Date")
    status = models.CharField(max_length=10, choices=STATUS_CHOICES, default='Present')
    time_in = models.TimeField(verbose_name="Time In", null=True, blank=True)
    time_out = models.TimeField(verbose_name="Time Out", null=True, blank=True)
    present_hours = models.DecimalField(max_digits=5, decimal_places=2, default=0, verbose_name="Present Hours")
    absent_hours = models.DecimalField(max_digits=5, decimal_places=2, default=0, verbose_name="Absent Hours")
    late_time = models.DecimalField(max_digits=5, decimal_places=2, default=0, verbose_name="Late Time (Hours)")
    notes = models.TextField(blank=True, null=True, verbose_name="Notes")
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        ordering = ['-date', '-created_at']
        unique_together = ['employee', 'date']
        verbose_name = "Attendance"
        verbose_name_plural = "Attendance Records"
        permissions = [
            ("view_attendance_registry", "Can view attendance registry"),
            ("edit_attendance_registry", "Can edit attendance registry"),
            ("delete_attendance_registry", "Can delete attendance registry"),
            ("manage_attendance_registry", "Can fully manage attendance registry"),
            
            ("view_attendance_weekly", "Can view weekly attendance"),
            ("edit_attendance_weekly", "Can edit weekly attendance"),
            ("delete_attendance_weekly", "Can delete weekly attendance"),
            ("manage_attendance_weekly", "Can fully manage weekly attendance"),
            
            ("view_attendance_monthly", "Can view monthly attendance"),
            ("edit_attendance_monthly", "Can edit monthly attendance"),
            ("delete_attendance_monthly", "Can delete monthly attendance"),
            ("manage_attendance_monthly", "Can fully manage monthly attendance"),
            
            ("view_attendance_yearly", "Can view yearly attendance"),
            ("edit_attendance_yearly", "Can edit yearly attendance"),
            ("delete_attendance_yearly", "Can delete yearly attendance"),
            ("manage_attendance_yearly", "Can fully manage yearly attendance"),
        ]
    
    def __str__(self):
        return f"{self.employee.name} - {self.date} ({self.status})"
    
    def calculate_attendance(self):
        """
        Calculate attendance based on 4-hour session (8:00 AM to 12:00 PM)
        """
        WORK_START = time(8, 0)  # 8:00 AM
        TOTAL_HOURS = 4
        
        # Handle Absent status - no time calculation needed
        if self.status == 'Absent':
            self.present_hours = 0
            self.absent_hours = TOTAL_HOURS
            self.late_time = 0
            self.time_in = None
            self.time_out = None
            return
        
        # Handle Present or Late status with times
        if self.time_in and self.time_out:
            # Validate times - time_out should be after time_in
            time_in_datetime = datetime.combine(datetime.today(), self.time_in)
            time_out_datetime = datetime.combine(datetime.today(), self.time_out)
            
            # If time_out is before time_in, assume next day or set to same day max
            if time_out_datetime < time_in_datetime:
                # For same-day work, if out time is less, assume error - set minimal hours
                self.present_hours = 0
                self.absent_hours = TOTAL_HOURS
                self.late_time = 0
                return
            
            # Calculate late time if employee came after work start
            work_start_datetime = datetime.combine(datetime.today(), WORK_START)
            if self.time_in > WORK_START:
                late_delta = time_in_datetime - work_start_datetime
                # Calculate metric in hours (float)
                self.late_time = round(late_delta.total_seconds() / 3600, 2)
                
                # Only auto-set to Late if user hasn't explicitly chosen Present
                # and if late by more than 5 minutes (tolerance)
                if late_delta.total_seconds() > 300 and self.status != 'Present':
                    self.status = 'Late'
            else:
                self.late_time = 0
                # If came on time or early and status is Late, keep it as is (user choice)
            
            # Calculate actual hours worked
            work_delta = time_out_datetime - time_in_datetime
            hours_worked = work_delta.total_seconds() / 3600
            
            # Cap present hours at maximum work hours (4 hours)
            self.present_hours = round(min(hours_worked, TOTAL_HOURS), 2)
            
            # Calculate absent hours (remaining time from 4 hour shift)
            self.absent_hours = round(max(TOTAL_HOURS - self.present_hours, 0), 2)
        
        elif self.status in ['Present', 'Late']:
            # If status is Present or Late but times are missing, set to 0
            # This handles partial form submissions
            if not self.time_in or not self.time_out:
                self.present_hours = 0
                self.absent_hours = TOTAL_HOURS
                self.late_time = 0
        else:
            # Default case - no times, no status
            self.present_hours = 0
            self.absent_hours = TOTAL_HOURS
            self.late_time = 0
    
    def save(self, *args, **kwargs):
        self.calculate_attendance()
        super().save(*args, **kwargs)

    @property
    def late_minutes(self):
        """
        Calculate the exact number of minutes late.
        Returns 0 if not late or if time_in is missing.
        """
        if self.status != 'Late' or not self.time_in:
            return 0
            
        WORK_START = time(8, 0)
        # If came before or at 8:00, not late in minutes
        if self.time_in <= WORK_START:
            return 0
            
        # Calculate difference
        time_in_datetime = datetime.combine(datetime.today(), self.time_in)
        work_start_datetime = datetime.combine(datetime.today(), WORK_START)
        diff = time_in_datetime - work_start_datetime
        
        return int(diff.total_seconds() / 60)
    
    @property
    def late_display(self):
        """
        Display lateness in hours and minutes format.
        Example: "2 hours and 20 minutes" or "45 minutes"
        """
        total_minutes = self.late_minutes
        
        if total_minutes == 0:
            return "0 minutes"
        
        hours = total_minutes // 60
        minutes = total_minutes % 60
        
        if hours > 0 and minutes > 0:
            return f"{hours} hour{'s' if hours != 1 else ''} and {minutes} minute{'s' if minutes != 1 else ''}"
        elif hours > 0:
            return f"{hours} hour{'s' if hours != 1 else ''}"
        else:
            return f"{minutes} minute{'s' if minutes != 1 else ''}"
    
    @property
    def hours_display(self):
        """
        Display present hours in hours and minutes format.
        Example: "1 hour and 30 minutes" or "45 minutes" or "2 hours"
        """
        if not self.present_hours:
            return "0 minutes"
        
        # Convert decimal hours to total minutes
        total_minutes = int(float(self.present_hours) * 60)
        
        if total_minutes == 0:
            return "0 minutes"
        
        hours = total_minutes // 60
        minutes = total_minutes % 60
        
        if hours > 0 and minutes > 0:
            return f"{hours} hour{'s' if hours != 1 else ''} and {minutes} minute{'s' if minutes != 1 else ''}"
        elif hours > 0:
            return f"{hours} hour{'s' if hours != 1 else ''}"
        else:
            return f"{minutes} minute{'s' if minutes != 1 else ''}"



class Profile(models.Model):
    user = models.OneToOneField('auth.User', on_delete=models.CASCADE, related_name='profile')
    employee = models.OneToOneField(Employee, on_delete=models.SET_NULL, null=True, blank=True, related_name='user_profile')
    bio = models.TextField(blank=True, null=True, verbose_name="Biography")
    profile_image = models.ImageField(upload_to='profiles/', blank=True, null=True, verbose_name="Profile Image")
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        verbose_name = "User Profile"
        verbose_name_plural = "User Profiles"
        permissions = [
            ("view_user_management", "Can view user management"),
            ("edit_user_management", "Can edit user management"),
            ("delete_user_management", "Can delete user management"),
            ("manage_user_management", "Can fully manage user management"),
        ]
    
    def __str__(self):
        return f"{self.user.username}'s Profile"


class Report(models.Model):
    """Model for storing written reports"""
    REPORT_TYPE_CHOICES = [
        ('daily', 'Daily Report'),
        ('weekly', 'Weekly Report'),
        ('monthly', 'Monthly Report'),
        ('yearly', 'Yearly Report'),
    ]
    
    STATUS_CHOICES = [
        ('draft', 'Draft'),
        ('sent', 'Sent'),
    ]
    
    title = models.CharField(max_length=200, verbose_name="Report Title")
    content = models.TextField(verbose_name="Report Content")
    report_type = models.CharField(max_length=20, choices=REPORT_TYPE_CHOICES, default='daily')
    report_date = models.DateField(verbose_name="Report Date")
    # Link to specific employee (optional)
    employee = models.ForeignKey('Employee', on_delete=models.SET_NULL, null=True, blank=True, related_name='reports')
    start_date = models.DateField(null=True, blank=True, verbose_name="Period Start")
    end_date = models.DateField(null=True, blank=True, verbose_name="Period End")
    status = models.CharField(max_length=10, choices=STATUS_CHOICES, default='draft')
    
    # Statistics snapshot
    total_employees = models.IntegerField(default=0)
    present_count = models.IntegerField(default=0)
    late_count = models.IntegerField(default=0)
    absent_count = models.IntegerField(default=0)
    
    created_by = models.ForeignKey('auth.User', on_delete=models.SET_NULL, null=True, related_name='reports')
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        ordering = ['-created_at']
        verbose_name = "Report"
        verbose_name_plural = "Reports"
        permissions = [
            ("view_reports_permissions", "Can view reports and permissions"),
            ("edit_reports_permissions", "Can edit reports and permissions"),
            ("delete_reports_permissions", "Can delete reports and permissions"),
            ("manage_reports_permissions", "Can fully manage reports and permissions"),
        ]
    
    def __str__(self):
        return f"{self.title} ({self.get_report_type_display()}) - {self.report_date}"


# ============= ROLE-BASED ACCESS CONTROL (RBAC) =============

class Role(models.Model):
    """Custom role for RBAC system"""
    name = models.CharField(max_length=100, unique=True, verbose_name="Role Name")
    description = models.TextField(blank=True, null=True, verbose_name="Description")
    is_active = models.BooleanField(default=True, verbose_name="Active")
    
    # Global action restrictions for this role
    can_download = models.BooleanField(default=True, verbose_name="Can Download")
    can_print = models.BooleanField(default=True, verbose_name="Can Print")
    can_export_excel = models.BooleanField(default=True, verbose_name="Can Export Excel")
    can_export_pdf = models.BooleanField(default=True, verbose_name="Can Export PDF")
    
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        ordering = ['name']
        verbose_name = "Role"
        verbose_name_plural = "Roles"
    
    def __str__(self):
        return self.name
    
    def get_module_permission(self, module_code):
        """Get the permission level for a specific module"""
        try:
            return self.module_permissions.get(module=module_code)
        except ModulePermission.DoesNotExist:
            return None


class ModulePermission(models.Model):
    """Permission settings for each module within a role"""
    
    # Module choices
    MODULE_CHOICES = [
        ('attendance', 'Attendance'),
        ('employee_attendance', 'Employee Attendance'),
        ('weekly_attendance', 'Weekly Attendance'),
        ('monthly_attendance', 'Monthly Attendance'),
        ('yearly_attendance', 'Yearly Attendance'),
        ('monthly_reports', 'Monthly Reports'),
        ('profile', 'Profile'),
        ('user_management', 'User Management'),
        ('role_management', 'Role Management'),
    ]
    
    # Permission level choices
    PERMISSION_CHOICES = [
        ('no_access', 'No access'),
        ('view_only', 'View only'),
        ('view_edit', 'View & Edit only'),
        ('view_edit_delete', 'View, Edit & Delete only'),
        ('view_add_edit_delete', 'View, Add, Edit & Delete'),
        ('print_only', 'Print'),
        ('pdf_only', 'PDF'),
        ('excel_only', 'Excel'),
        ('all_exports', 'Excel, PDF & Print'),
        ('full_access', 'Full access (all permissions allowed)'),
    ]
    
    role = models.ForeignKey(Role, on_delete=models.CASCADE, related_name='module_permissions')
    module = models.CharField(max_length=50, choices=MODULE_CHOICES)
    permission_level = models.CharField(max_length=30, choices=PERMISSION_CHOICES, default='no_access')
    
    # Module-specific action restrictions (override role defaults)
    can_download = models.BooleanField(default=True, verbose_name="Can Download")
    can_print = models.BooleanField(default=True, verbose_name="Can Print")
    can_export_excel = models.BooleanField(default=True, verbose_name="Can Export Excel")
    can_export_pdf = models.BooleanField(default=True, verbose_name="Can Export PDF")
    
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        ordering = ['role', 'module']
        unique_together = ['role', 'module']
        verbose_name = "Module Permission"
        verbose_name_plural = "Module Permissions"
    
    def __str__(self):
        return f"{self.role.name} - {self.get_module_display()} ({self.get_permission_level_display()})"
    
    # Permission checking methods - Linked Hierarchically
    def can_view(self):
        if self.permission_level == 'no_access':
            return False
        return True # All other levels imply at least View access
    
    def can_add(self):
        return self.permission_level in ['view_add_edit_delete', 'full_access']
    
    def can_edit(self):
        return self.permission_level in ['view_edit', 'view_edit_delete', 'view_add_edit_delete', 'full_access']
    
    def can_delete(self):
        return self.permission_level in ['view_edit_delete', 'view_add_edit_delete', 'full_access']
    
    def has_print_access(self):
        # Explicit level OR checkbox
        if self.permission_level in ['print_only', 'all_exports', 'full_access']:
            return True
        return self.can_print
        
    def has_pdf_access(self):
        if self.permission_level in ['pdf_only', 'all_exports', 'full_access']:
            return True
        return self.can_export_pdf
        
    def has_excel_access(self):
        if self.permission_level in ['excel_only', 'all_exports', 'full_access']:
            return True
        return self.can_export_excel

    def has_full_access(self):
        return self.permission_level == 'full_access'


class UserRole(models.Model):
    """Link between User and Role"""
    user = models.OneToOneField('auth.User', on_delete=models.CASCADE, related_name='user_role')
    role = models.ForeignKey(Role, on_delete=models.SET_NULL, null=True, blank=True, related_name='users')
    
    # User-specific overrides (optional - if null, uses role settings)
    can_download_override = models.BooleanField(null=True, blank=True, verbose_name="Override: Can Download")
    can_print_override = models.BooleanField(null=True, blank=True, verbose_name="Override: Can Print")
    can_export_excel_override = models.BooleanField(null=True, blank=True, verbose_name="Override: Can Export Excel")
    can_export_pdf_override = models.BooleanField(null=True, blank=True, verbose_name="Override: Can Export PDF")
    
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        verbose_name = "User Role Assignment"
        verbose_name_plural = "User Role Assignments"
    
    def __str__(self):
        role_name = self.role.name if self.role else "No Role"
        return f"{self.user.username} - {role_name}"
    
    def get_permission(self, module_code):
        """Get effective permission for a module"""
        if not self.role:
            return None
        return self.role.get_module_permission(module_code)
    
    def can_view(self, module_code):
        """Check if user can view a module"""
        perm = self.get_permission(module_code)
        return perm.can_view() if perm else False
    
    def can_add(self, module_code):
        """Check if user can add in a module"""
        perm = self.get_permission(module_code)
        return perm.can_add() if perm else False
    
    def can_edit(self, module_code):
        """Check if user can edit in a module"""
        perm = self.get_permission(module_code)
        return perm.can_edit() if perm else False
    
    def can_delete(self, module_code):
        """Check if user can delete in a module"""
        perm = self.get_permission(module_code)
        return perm.can_delete() if perm else False
    
    def can_download(self, module_code=None):
        """Check if user can download (with optional module override)"""
        if self.can_download_override is not None:
            return self.can_download_override
        if module_code:
            perm = self.get_permission(module_code)
            if perm:
                return perm.can_download
        return self.role.can_download if self.role else False
    
    def can_print(self, module_code=None):
        """Check if user can print (with optional module override)"""
        if self.can_print_override is not None:
            return self.can_print_override
        if module_code:
            perm = self.get_permission(module_code)
            if perm:
                return perm.has_print_access()
        return self.role.can_print if self.role else False
    
    def can_export_excel(self, module_code=None):
        """Check if user can export to Excel (with optional module override)"""
        if self.can_export_excel_override is not None:
            return self.can_export_excel_override
        if module_code:
            perm = self.get_permission(module_code)
            if perm:
                return perm.has_excel_access()
        return self.role.can_export_excel if self.role else False
    
    def can_export_pdf(self, module_code=None):
        """Check if user can export to PDF (with optional module override)"""
        if self.can_export_pdf_override is not None:
            return self.can_export_pdf_override
        if module_code:
            perm = self.get_permission(module_code)
            if perm:
                return perm.has_pdf_access()
        return self.role.can_export_pdf if self.role else False

