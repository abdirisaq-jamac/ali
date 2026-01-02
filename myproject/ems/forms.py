from django import forms
from .models import Employee, Attendance, Profile
from django.contrib.auth.models import User, Group


class EmployeeForm(forms.ModelForm):
    class Meta:
        model = Employee
        fields = ['form_number', 'name', 'employee_id', 'title', 'phone', 
                  'gender', 'age', 'education_level', 'faculty', 'address', 'image']
        widgets = {
            'form_number': forms.TextInput(attrs={
                'class': 'form-control'
            }),
            'name': forms.TextInput(attrs={
                'class': 'form-control'
            }),
            'employee_id': forms.TextInput(attrs={
                'class': 'form-control'
            }),
            'title': forms.TextInput(attrs={
                'class': 'form-control'
            }),
            'phone': forms.TextInput(attrs={
                'class': 'form-control'
            }),
            'gender': forms.Select(attrs={
                'class': 'form-select'
            }),
            'age': forms.NumberInput(attrs={
                'class': 'form-control',
                'min': '18',
                'max': '100'
            }),
            'education_level': forms.Select(attrs={
                'class': 'form-select'
            }),
            'faculty': forms.TextInput(attrs={
                'class': 'form-control'
            }),
            'address': forms.Textarea(attrs={
                'class': 'form-control',
                'rows': 3
            }),
            'image': forms.FileInput(attrs={
                'class': 'form-control',
                'accept': 'image/*'
            }),
        }
    
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
    
    def clean(self):
        cleaned_data = super().clean()
        return cleaned_data


class AttendanceForm(forms.ModelForm):
    class Meta:
        model = Attendance
        fields = ['employee', 'date', 'status', 'time_in', 'time_out', 'notes']
        widgets = {
            'employee': forms.Select(attrs={
                'class': 'form-select',
                'id': 'employee-select'
            }),
            'date': forms.DateInput(attrs={
                'class': 'form-control',
                'type': 'date'
            }),
            'status': forms.Select(attrs={
                'class': 'form-select',
                'id': 'status-select'
            }),
            'time_in': forms.TimeInput(attrs={
                'class': 'form-control',
                'type': 'time',
                'id': 'time-in'
            }),
            'time_out': forms.TimeInput(attrs={
                'class': 'form-control',
                'type': 'time',
                'id': 'time-out'
            }),
            'notes': forms.Textarea(attrs={
                'class': 'form-control',
                'rows': 3,
                'placeholder': 'Additional notes (optional)'
            }),
        }
    
    def clean(self):
        """Validate attendance form data"""
        cleaned_data = super().clean()
        status = cleaned_data.get('status')
        time_in = cleaned_data.get('time_in')
        time_out = cleaned_data.get('time_out')
        
        # For Present or Late status, times are required
        if status in ['Present', 'Late']:
            if not time_in:
                self.add_error('time_in', 'Time In is required for Present/Late status.')
            if not time_out:
                self.add_error('time_out', 'Time Out is required for Present/Late status.')
            
            # Validate time_out is after time_in
            if time_in and time_out:
                if time_out <= time_in:
                    self.add_error('time_out', 'Time Out must be after Time In.')
        
        # For Absent status, clear times
        if status == 'Absent':
            cleaned_data['time_in'] = None
            cleaned_data['time_out'] = None
        
        return cleaned_data



class ProfileForm(forms.ModelForm):
    username = forms.CharField(max_length=150, required=False, widget=forms.TextInput(attrs={
        'class': 'form-control',
        'readonly': 'readonly'
    }))
    email = forms.EmailField(required=False, widget=forms.EmailInput(attrs={
        'class': 'form-control'
    }))
    
    class Meta:
        model = Profile
        fields = ['employee', 'bio', 'profile_image']
        widgets = {
            'employee': forms.Select(attrs={
                'class': 'form-select'
            }),
            'bio': forms.Textarea(attrs={
                'class': 'form-control',
                'rows': 4
            }),
            'profile_image': forms.FileInput(attrs={
                'class': 'form-control',
                'accept': 'image/*'
            }),
        }
    
    def __init__(self, *args, **kwargs):
        user = kwargs.pop('user', None)
        super().__init__(*args, **kwargs)
        if user:
            self.fields['username'].initial = user.username
            self.fields['email'].initial = user.email


class ReportFilterForm(forms.Form):
    REPORT_TYPE_CHOICES = [
        ('', 'All Records'),
        ('daily', 'Daily'),
        ('weekly', 'Weekly'),
        ('monthly', 'Monthly'),
        ('yearly', 'Yearly'),
    ]
    
    employee = forms.ModelChoiceField(
        queryset=Employee.objects.all(),
        required=False,
        empty_label="All Employees",
        widget=forms.Select(attrs={'class': 'form-select'})
    )
    
    report_type = forms.ChoiceField(
        choices=REPORT_TYPE_CHOICES,
        required=False,
        widget=forms.Select(attrs={'class': 'form-select'})
    )
    
    start_date = forms.DateField(
        required=False,
        widget=forms.DateInput(attrs={
            'class': 'form-control',
            'type': 'date'
        })
    )
    
    end_date = forms.DateField(
        required=False,
        widget=forms.DateInput(attrs={
            'class': 'form-control',
            'type': 'date'
        })
    )
    
    status = forms.ChoiceField(
        choices=[('', 'All Status')] + Attendance.STATUS_CHOICES,
        required=False,
        widget=forms.Select(attrs={'class': 'form-select'})
    )


class WriteReportForm(forms.Form):
    """Form for writing and submitting reports"""
    REPORT_TYPE_CHOICES = [
        ('daily', 'Daily Report'),
        ('weekly', 'Weekly Report'),
        ('monthly', 'Monthly Report'),
        ('yearly', 'Yearly Report'),
    ]
    
    title = forms.CharField(
        max_length=200,
        widget=forms.TextInput(attrs={
            'class': 'form-control'
        })
    )
    
    report_type = forms.ChoiceField(
        choices=REPORT_TYPE_CHOICES,
        widget=forms.Select(attrs={'class': 'form-select'})
    )
    
    report_date = forms.DateField(
        widget=forms.DateInput(attrs={
            'class': 'form-control',
            'type': 'date'
        })
    )
    
    employee = forms.ModelChoiceField(
        queryset=Employee.objects.all(),
        required=False,
        empty_label="All Employees (General Report)",
        widget=forms.Select(attrs={'class': 'form-select'})
    )
    
    content = forms.CharField(
        widget=forms.Textarea(attrs={
            'class': 'form-control',
            'rows': 8
        })
    )


from .models import Role, ModulePermission, UserRole

# ============= ROLE-BASED ACCESS CONTROL FORMS =============

class RoleForm(forms.ModelForm):
    """Form for creating and editing roles"""
    class Meta:
        model = Role
        fields = ['name', 'description', 'is_active', 'can_download', 'can_print', 'can_export_excel', 'can_export_pdf']
        widgets = {
            'name': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Enter role name'}),
            'description': forms.Textarea(attrs={'class': 'form-control', 'rows': 3, 'placeholder': 'Role description (optional)'}),
            'is_active': forms.CheckboxInput(attrs={'class': 'form-check-input'}),
            'can_download': forms.CheckboxInput(attrs={'class': 'form-check-input'}),
            'can_print': forms.CheckboxInput(attrs={'class': 'form-check-input'}),
            'can_export_excel': forms.CheckboxInput(attrs={'class': 'form-check-input'}),
            'can_export_pdf': forms.CheckboxInput(attrs={'class': 'form-check-input'}),
        }


class ModulePermissionForm(forms.ModelForm):
    """Form for setting permissions on a specific module"""
    class Meta:
        model = ModulePermission
        fields = ['module', 'permission_level', 'can_download', 'can_print', 'can_export_excel', 'can_export_pdf']
        widgets = {
            'module': forms.Select(attrs={'class': 'form-select'}),
            'permission_level': forms.Select(attrs={'class': 'form-select'}),
            'can_download': forms.CheckboxInput(attrs={'class': 'form-check-input'}),
            'can_print': forms.CheckboxInput(attrs={'class': 'form-check-input'}),
            'can_export_excel': forms.CheckboxInput(attrs={'class': 'form-check-input'}),
            'can_export_pdf': forms.CheckboxInput(attrs={'class': 'form-check-input'}),
        }


class UserCreateForm(forms.ModelForm):
    """Form for creating a new user with role assignment and full control"""
    password = forms.CharField(
        widget=forms.PasswordInput(attrs={'class': 'form-control', 'placeholder': 'Enter password'})
    )
    confirm_password = forms.CharField(
        widget=forms.PasswordInput(attrs={'class': 'form-control', 'placeholder': 'Confirm password'})
    )
    email = forms.EmailField(
        required=False,
        widget=forms.EmailInput(attrs={'class': 'form-control', 'placeholder': 'Email address (optional)'})
    )
    role = forms.ModelChoiceField(
        queryset=Role.objects.filter(is_active=True),
        required=False,
        empty_label="-- Select Existing Role --",
        widget=forms.Select(attrs={'class': 'form-select', 'id': 'role_select'})
    )
    manual_role = forms.CharField(
        required=False,
        max_length=100,
        widget=forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Or type a new role name manually...'})
    )
    
    # User-specific overrides
    can_download_override = forms.NullBooleanField(
        required=False,
        widget=forms.Select(
            choices=[('', 'Use Role Setting'), ('true', 'Allow'), ('false', 'Deny')],
            attrs={'class': 'form-select'}
        )
    )
    can_print_override = forms.NullBooleanField(
        required=False,
        widget=forms.Select(
            choices=[('', 'Use Role Setting'), ('true', 'Allow'), ('false', 'Deny')],
            attrs={'class': 'form-select'}
        )
    )
    can_export_excel_override = forms.NullBooleanField(
        required=False,
        widget=forms.Select(
            choices=[('', 'Use Role Setting'), ('true', 'Allow'), ('false', 'Deny')],
            attrs={'class': 'form-select'}
        )
    )
    can_export_pdf_override = forms.NullBooleanField(
        required=False,
        widget=forms.Select(
            choices=[('', 'Use Role Setting'), ('true', 'Allow'), ('false', 'Deny')],
            attrs={'class': 'form-select'}
        )
    )

    class Meta:
        model = User
        fields = ['username', 'email', 'is_active', 'is_staff']
        widgets = {
            'username': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Username'}),
            'is_active': forms.CheckboxInput(attrs={'class': 'form-check-input'}),
            'is_staff': forms.CheckboxInput(attrs={'class': 'form-check-input'}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        # Add permission fields for each module
        from .models import ModulePermission
        for module_code, module_name in ModulePermission.MODULE_CHOICES:
            self.fields[f'perm_{module_code}'] = forms.ChoiceField(
                choices=ModulePermission.PERMISSION_CHOICES,
                required=False,
                initial='no_access',
                widget=forms.Select(attrs={'class': 'form-select text-xs'})
            )

    def clean_confirm_password(self):
        password = self.cleaned_data.get('password')
        confirm_password = self.cleaned_data.get('confirm_password')
        if password and confirm_password and password != confirm_password:
            raise forms.ValidationError("Passwords do not match.")
        return confirm_password
    
    def _parse_nullable_bool(self, value):
        """Convert form value to nullable boolean"""
        if value == '' or value is None:
            return None
        if value == 'true' or value is True:
            return True
        if value == 'false' or value is False:
            return False
        return None

    def save(self, commit=True):
        user = super().save(commit=False)
        user.set_password(self.cleaned_data["password"])
        if commit:
            user.save()
            # Create or update UserRole
            role = self.cleaned_data.get('role')
            manual_role = self.cleaned_data.get('manual_role')
            
            if manual_role:
                # Create role if manually entered
                from .models import Role, ModulePermission
                role, created = Role.objects.get_or_create(name=manual_role)
                
                # Save permissions for this new role
                for module_code, _ in ModulePermission.MODULE_CHOICES:
                    perm_level = self.cleaned_data.get(f'perm_{module_code}')
                    ModulePermission.objects.update_or_create(
                        role=role, module=module_code,
                        defaults={'permission_level': perm_level}
                    )
            
            user_role, created = UserRole.objects.get_or_create(user=user)
            user_role.role = role
            user_role.can_download_override = self._parse_nullable_bool(self.cleaned_data.get('can_download_override'))
            user_role.can_print_override = self._parse_nullable_bool(self.cleaned_data.get('can_print_override'))
            user_role.can_export_excel_override = self._parse_nullable_bool(self.cleaned_data.get('can_export_excel_override'))
            user_role.can_export_pdf_override = self._parse_nullable_bool(self.cleaned_data.get('can_export_pdf_override'))
            user_role.save()
        return user


class UserUpdateForm(forms.ModelForm):
    """Form for updating an existing user with role assignment"""
    email = forms.EmailField(
        required=False,
        widget=forms.EmailInput(attrs={'class': 'form-control', 'placeholder': 'Email address (optional)'})
    )
    role = forms.ModelChoiceField(
        queryset=Role.objects.filter(is_active=True),
        required=False,
        empty_label="-- Select Existing Role --",
        widget=forms.Select(attrs={'class': 'form-select', 'id': 'role_select'})
    )
    manual_role = forms.CharField(
        required=False,
        max_length=100,
        widget=forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Or type a new role name manually...'})
    )
    
    # User-specific overrides
    can_download_override = forms.ChoiceField(
        required=False,
        choices=[('', 'Use Role Setting'), ('true', 'Allow'), ('false', 'Deny')],
        widget=forms.Select(attrs={'class': 'form-select'})
    )
    can_print_override = forms.ChoiceField(
        required=False,
        choices=[('', 'Use Role Setting'), ('true', 'Allow'), ('false', 'Deny')],
        widget=forms.Select(attrs={'class': 'form-select'})
    )
    can_export_excel_override = forms.ChoiceField(
        required=False,
        choices=[('', 'Use Role Setting'), ('true', 'Allow'), ('false', 'Deny')],
        widget=forms.Select(attrs={'class': 'form-select'})
    )
    can_export_pdf_override = forms.ChoiceField(
        required=False,
        choices=[('', 'Use Role Setting'), ('true', 'Allow'), ('false', 'Deny')],
        widget=forms.Select(attrs={'class': 'form-select'})
    )

    class Meta:
        model = User
        fields = ['username', 'email', 'is_active', 'is_staff']
        widgets = {
            'username': forms.TextInput(attrs={'class': 'form-control'}),
            'is_active': forms.CheckboxInput(attrs={'class': 'form-check-input'}),
            'is_staff': forms.CheckboxInput(attrs={'class': 'form-check-input'}),
        }
    
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        # Add permission fields for each module
        from .models import ModulePermission
        for module_code, module_name in ModulePermission.MODULE_CHOICES:
            self.fields[f'perm_{module_code}'] = forms.ChoiceField(
                choices=ModulePermission.PERMISSION_CHOICES,
                required=False,
                initial='no_access',
                widget=forms.Select(attrs={'class': 'form-select text-xs'})
            )

        # Pre-fill role and overrides if user has a UserRole
        if self.instance and self.instance.pk:
            try:
                user_role = self.instance.user_role
                self.fields['role'].initial = user_role.role
                
                # Pre-fill module permissions if role exists
                if user_role.role:
                    for module_code, _ in ModulePermission.MODULE_CHOICES:
                        perm = user_role.role.get_module_permission(module_code)
                        if perm:
                            self.fields[f'perm_{module_code}'].initial = perm.permission_level
                # Convert boolean to string for ChoiceField
                if user_role.can_download_override is True:
                    self.fields['can_download_override'].initial = 'true'
                elif user_role.can_download_override is False:
                    self.fields['can_download_override'].initial = 'false'
                else:
                    self.fields['can_download_override'].initial = ''
                    
                if user_role.can_print_override is True:
                    self.fields['can_print_override'].initial = 'true'
                elif user_role.can_print_override is False:
                    self.fields['can_print_override'].initial = 'false'
                else:
                    self.fields['can_print_override'].initial = ''
                    
                if user_role.can_export_excel_override is True:
                    self.fields['can_export_excel_override'].initial = 'true'
                elif user_role.can_export_excel_override is False:
                    self.fields['can_export_excel_override'].initial = 'false'
                else:
                    self.fields['can_export_excel_override'].initial = ''
                    
                if user_role.can_export_pdf_override is True:
                    self.fields['can_export_pdf_override'].initial = 'true'
                elif user_role.can_export_pdf_override is False:
                    self.fields['can_export_pdf_override'].initial = 'false'
                else:
                    self.fields['can_export_pdf_override'].initial = ''
            except UserRole.DoesNotExist:
                pass
    
    def _parse_nullable_bool(self, value):
        """Convert form value to nullable boolean"""
        if value == '' or value is None:
            return None
        if value == 'true' or value is True:
            return True
        if value == 'false' or value is False:
            return False
        return None

    def save(self, commit=True):
        user = super().save(commit=False)
        if commit:
            user.save()
            # Create or update UserRole
            role = self.cleaned_data.get('role')
            manual_role = self.cleaned_data.get('manual_role')
            
            if manual_role:
                # Create role if manually entered
                from .models import Role, ModulePermission
                role, created = Role.objects.get_or_create(name=manual_role)
                
                # Save permissions for this new role
                for module_code, _ in ModulePermission.MODULE_CHOICES:
                    perm_level = self.cleaned_data.get(f'perm_{module_code}')
                    ModulePermission.objects.update_or_create(
                        role=role, module=module_code,
                        defaults={'permission_level': perm_level}
                    )
                
            user_role, created = UserRole.objects.get_or_create(user=user)
            user_role.role = role
            user_role.can_download_override = self._parse_nullable_bool(self.cleaned_data.get('can_download_override'))
            user_role.can_print_override = self._parse_nullable_bool(self.cleaned_data.get('can_print_override'))
            user_role.can_export_excel_override = self._parse_nullable_bool(self.cleaned_data.get('can_export_excel_override'))
            user_role.can_export_pdf_override = self._parse_nullable_bool(self.cleaned_data.get('can_export_pdf_override'))
            user_role.save()
        return user

