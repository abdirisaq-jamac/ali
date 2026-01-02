from django.core.management.base import BaseManagementCommand
from django.contrib.auth.models import Group, Permission
from django.contrib.contenttypes.models import ContentType
from ems.models import Employee, Attendance, Report, Profile

class Command(BaseManagementCommand):
    help = 'Creates default groups and permissions for the EMS application'

    def handle(self, *args, **options):
        # Define Groups
        groups = {
            'Administrators': {
                'description': 'Full access to all systems',
                'models': [Employee, Attendance, Report, Profile],
                'permissions': ['add', 'change', 'delete', 'view']
            },
            'Managers': {
                'description': 'Can manage employees and attendance, view reports',
                'models': [Employee, Attendance],
                'permissions': ['add', 'change', 'view'],
                'custom_permissions': [
                    ('view_report', Report),
                    ('add_report', Report),
                    ('change_report', Report),
                ]
            },
            'HR Staff': {
                'description': 'Can views and add employees/attendance',
                'models': [Employee],
                'permissions': ['add', 'change', 'view'],
                'custom_permissions': [
                    ('add_attendance', Attendance),
                    ('view_attendance', Attendance),
                ]
            },
            'Viewers': {
                'description': 'Read-only access',
                'models': [Employee, Attendance, Report],
                'permissions': ['view']
            }
        }

        for group_name, config in groups.items():
            group, created = Group.objects.get_or_create(name=group_name)
            if created:
                self.stdout.write(self.style.SUCCESS(f'Created group: {group_name}'))
            else:
                self.stdout.write(f'Updated group: {group_name}')

            # Clear existing permissions to reset/ensure state
            group.permissions.clear()

            # Assign standard model permissions
            for model_class in config.get('models', []):
                content_type = ContentType.objects.get_for_model(model_class)
                for action in config.get('permissions', []):
                    codename = f'{action}_{model_class._meta.model_name}'
                    try:
                        permission = Permission.objects.get(codename=codename, content_type=content_type)
                        group.permissions.add(permission)
                        self.stdout.write(f'  - Added {codename}')
                    except Permission.DoesNotExist:
                        self.stdout.write(self.style.WARNING(f'  - Permission {codename} not found'))

            # Assign specific custom permissions if any
            for codename, model_class in config.get('custom_permissions', []):
                content_type = ContentType.objects.get_for_model(model_class)
                try:
                    permission = Permission.objects.get(codename=codename, content_type=content_type)
                    group.permissions.add(permission)
                except Permission.DoesNotExist:
                     self.stdout.write(self.style.WARNING(f'  - Custom Permission {codename} not found'))

        self.stdout.write(self.style.SUCCESS('Successfully configured groups and permissions'))
