"""
Management command to set up default roles for the RBAC system.
Creates an Admin role with full access and assigns it to existing superusers.
"""
from django.core.management.base import BaseCommand
from django.contrib.auth.models import User
from ems.models import Role, ModulePermission, UserRole


class Command(BaseCommand):
    help = 'Create default roles for the RBAC system'

    def handle(self, *args, **options):
        self.stdout.write('Setting up default RBAC roles...\n')
        
        # All modules
        modules = [code for code, name in ModulePermission.MODULE_CHOICES]
        
        # Create Admin role with full access
        admin_role, created = Role.objects.get_or_create(
            name='Administrator',
            defaults={
                'description': 'Full system access with all permissions',
                'is_active': True,
                'can_download': True,
                'can_print': True,
                'can_export_excel': True,
                'can_export_pdf': True,
            }
        )
        if created:
            self.stdout.write(self.style.SUCCESS('* Created Administrator role'))
        else:
            self.stdout.write('  Administrator role already exists')
        
        # Set full access for all modules on Admin role
        for module_code in modules:
            perm, created = ModulePermission.objects.get_or_create(
                role=admin_role,
                module=module_code,
                defaults={
                    'permission_level': 'full_access',
                    'can_download': True,
                    'can_print': True,
                    'can_export_excel': True,
                    'can_export_pdf': True,
                }
            )
            if created:
                self.stdout.write(f'  * Added full access for {module_code}')
        
        # Create Manager role with view/edit access
        manager_role, created = Role.objects.get_or_create(
            name='Manager',
            defaults={
                'description': 'Can view and edit most modules, limited delete access',
                'is_active': True,
                'can_download': True,
                'can_print': True,
                'can_export_excel': True,
                'can_export_pdf': True,
            }
        )
        if created:
            self.stdout.write(self.style.SUCCESS('* Created Manager role'))
            
            # Set permissions for Manager
            manager_permissions = {
                'employee_attendance': 'view_add_edit_delete',
                'attendance': 'view_add_edit_delete',
                'weekly_attendance': 'view_only',
                'monthly_attendance': 'view_only',
                'yearly_attendance': 'view_only',
                'monthly_reports': 'view_add_edit_delete',
                'profile': 'view_edit',
                'user_management': 'view_only',
                'role_management': 'no_access',
            }
            
            for module_code, level in manager_permissions.items():
                ModulePermission.objects.get_or_create(
                    role=manager_role,
                    module=module_code,
                    defaults={
                        'permission_level': level,
                        'can_download': True,
                        'can_print': True,
                        'can_export_excel': True,
                        'can_export_pdf': True,
                    }
                )
        
        # Create Viewer role with view-only access
        viewer_role, created = Role.objects.get_or_create(
            name='Viewer',
            defaults={
                'description': 'Read-only access to most modules',
                'is_active': True,
                'can_download': False,
                'can_print': True,
                'can_export_excel': False,
                'can_export_pdf': False,
            }
        )
        if created:
            self.stdout.write(self.style.SUCCESS('* Created Viewer role'))
            
            # Set view-only permissions
            viewer_permissions = {
                'employee_attendance': 'view_only',
                'attendance': 'view_only',
                'weekly_attendance': 'view_only',
                'monthly_attendance': 'view_only',
                'yearly_attendance': 'view_only',
                'monthly_reports': 'view_only',
                'profile': 'view_edit',
                'user_management': 'no_access',
                'role_management': 'no_access',
            }
            
            for module_code, level in viewer_permissions.items():
                ModulePermission.objects.get_or_create(
                    role=viewer_role,
                    module=module_code,
                    defaults={
                        'permission_level': level,
                        'can_download': False,
                        'can_print': True,
                        'can_export_excel': False,
                        'can_export_pdf': False,
                    }
                )
        
        # Assign Admin role to staff users who don't have a role
        staff_users = User.objects.filter(is_staff=True)
        for user in staff_users:
            user_role, created = UserRole.objects.get_or_create(
                user=user,
                defaults={'role': admin_role}
            )
            if created:
                self.stdout.write(f'  * Assigned Administrator role to {user.username}')
            elif user_role.role is None:
                user_role.role = admin_role
                user_role.save()
                self.stdout.write(f'  * Updated {user.username} with Administrator role')
        
        self.stdout.write(self.style.SUCCESS('\n* RBAC setup complete!'))
        self.stdout.write('\nDefault roles created:')
        self.stdout.write('  • Administrator - Full system access')
        self.stdout.write('  • Manager - Can manage employees and attendance')
        self.stdout.write('  • Viewer - Read-only access to most modules')
