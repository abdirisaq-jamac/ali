import os
import django

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'myproject.settings')
django.setup()

from django.contrib.auth.models import Group, Permission, User
from django.contrib.contenttypes.models import ContentType
from ems.models import Employee, Attendance, Report, Profile

def setup():
    # Modules and their corresponding internal permission keys
    module_keys = {
        'Employee': 'employee_registry',
        'Attendance': 'attendance_registry',
        'Attendance Weekly': 'attendance_weekly',
        'Attendance Monthly': 'attendance_monthly',
        'Attendance Yearly': 'attendance_yearly',
        'Reports': 'reports_permissions',
        'Profile': 'profile_management',
    }

    # Model mapping for standard and custom permissions
    module_models = {
        'Employee': Employee,
        'Attendance': Attendance,
        'Attendance Weekly': Attendance,
        'Attendance Monthly': Attendance,
        'Attendance Yearly': Attendance,
        'Reports': Report,
        'Profile': Profile,
    }

    # Individual actions
    actions = {
        'View': ['view'],
        'Add': ['add'],
        'Edit': ['change', 'edit'],
        'Delete': ['delete'],
    }

    print("Starting modular permission setup (Employee, Attendance, Reports, Profile)...")

    for module_name, module_key in module_keys.items():
        model_class = module_models[module_name]
        content_type = ContentType.objects.get_for_model(model_class)
        
        for action_name, prefixes in actions.items():
            # Group name format: "Module Name Action" e.g., "Employee Add"
            group_name = f"{module_name} {action_name}"
            group, _ = Group.objects.get_or_create(name=group_name)
            group.permissions.clear()
            
            for prefix in prefixes:
                # 1. Try custom permission: prefix_module_key
                codename = f"{prefix}_{module_key}"
                try:
                    permission = Permission.objects.get(codename=codename, content_type=content_type)
                    group.permissions.add(permission)
                except Permission.DoesNotExist:
                    # 2. Try standard Django permission: prefix_modelname
                    std_codename = f"{prefix}_{model_class._meta.model_name}"
                    try:
                        permission = Permission.objects.get(codename=std_codename, content_type=content_type)
                        group.permissions.add(permission)
                    except Permission.DoesNotExist:
                        pass
            
            # Special case for Profile management: also allow managing User objects if Profile group is assigned
            if module_name == 'Profile':
                user_ct = ContentType.objects.get_for_model(User)
                for prefix in prefixes:
                    try:
                        user_perm = Permission.objects.get(codename=f"{prefix}_user", content_type=user_ct)
                        group.permissions.add(user_perm)
                    except Permission.DoesNotExist:
                        pass

    # Special Group for Administrators
    admin_group, _ = Group.objects.get_or_create(name='Administrators')
    for model in [Employee, Attendance, Report, Profile, User]:
        content_type = ContentType.objects.get_for_model(model)
        all_perms = Permission.objects.filter(content_type=content_type)
        admin_group.permissions.add(*all_perms)

    print("Permission setup complete.")

if __name__ == '__main__':
    setup()
