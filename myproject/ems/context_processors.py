"""
Context processors for RBAC system.
Provides user permissions and role information to all templates.
"""
from .models import UserRole, ModulePermission


def rbac_permissions(request):
    """
    Add RBAC permissions to template context.
    Returns a dictionary with permission checking functions.
    """
    context = {
        'rbac': {
            'can_view': {},
            'can_add': {},
            'can_edit': {},
            'can_delete': {},
            'can_print_module': {}, # Module-specific print
            'can_pdf_module': {},   # Module-specific PDF
            'can_excel_module': {}, # Module-specific Excel
            'can_download': False,
            'can_print': False,
            'can_export_excel': False,
            'can_export_pdf': False,
            'role_name': None,
            'is_superuser': False,
        }
    }
    
    if not request.user.is_authenticated:
        return context
    
    # Superusers have full access
    if request.user.is_superuser:
        context['rbac']['is_superuser'] = True
        context['rbac']['can_download'] = True
        context['rbac']['can_print'] = True
        context['rbac']['can_export_excel'] = True
        context['rbac']['can_export_pdf'] = True
        
        # Set all module permissions to True for superuser
        module_codes = [code for code, name in ModulePermission.MODULE_CHOICES]
        for module_code in module_codes:
            context['rbac']['can_view'][module_code] = True
            context['rbac']['can_add'][module_code] = True
            context['rbac']['can_edit'][module_code] = True
            context['rbac']['can_delete'][module_code] = True
            context['rbac']['can_print_module'][module_code] = True
            context['rbac']['can_pdf_module'][module_code] = True
            context['rbac']['can_excel_module'][module_code] = True
        
        return context
    
    # Get user's role
    try:
        user_role = request.user.user_role
        if user_role.role:
            context['rbac']['role_name'] = user_role.role.name
            
            # Global action permissions
            context['rbac']['can_download'] = user_role.can_download()
            context['rbac']['can_print'] = user_role.can_print()
            context['rbac']['can_export_excel'] = user_role.can_export_excel()
            context['rbac']['can_export_pdf'] = user_role.can_export_pdf()
            
            # Module-specific permissions
            module_codes = [code for code, name in ModulePermission.MODULE_CHOICES]
            for module_code in module_codes:
                context['rbac']['can_view'][module_code] = user_role.can_view(module_code)
                context['rbac']['can_add'][module_code] = user_role.can_add(module_code)
                context['rbac']['can_edit'][module_code] = user_role.can_edit(module_code)
                context['rbac']['can_delete'][module_code] = user_role.can_delete(module_code)
                context['rbac']['can_print_module'][module_code] = user_role.can_print(module_code)
                context['rbac']['can_pdf_module'][module_code] = user_role.can_export_pdf(module_code)
                context['rbac']['can_excel_module'][module_code] = user_role.can_export_excel(module_code)
    except UserRole.DoesNotExist:
        pass
    
    return context


def get_user_permissions(user):
    """
    Utility function to get user permissions (for use in views).
    Returns a dictionary with all permission settings.
    """
    permissions = {
        'can_view': {},
        'can_add': {},
        'can_edit': {},
        'can_delete': {},
        'can_print_module': {},
        'can_pdf_module': {},
        'can_excel_module': {},
        'can_download': False,
        'can_print': False,
        'can_export_excel': False,
        'can_export_pdf': False,
        'role_name': None,
        'is_superuser': user.is_superuser if user.is_authenticated else False,
    }
    
    if not user.is_authenticated:
        return permissions
    
    # Superusers have full access
    if user.is_superuser:
        permissions['can_download'] = True
        permissions['can_print'] = True
        permissions['can_export_excel'] = True
        permissions['can_export_pdf'] = True
        
        module_codes = [code for code, name in ModulePermission.MODULE_CHOICES]
        for module_code in module_codes:
            permissions['can_view'][module_code] = True
            permissions['can_add'][module_code] = True
            permissions['can_edit'][module_code] = True
            permissions['can_delete'][module_code] = True
            permissions['can_print_module'][module_code] = True
            permissions['can_pdf_module'][module_code] = True
            permissions['can_excel_module'][module_code] = True
        
        return permissions
    
    # Get user's role
    try:
        user_role = user.user_role
        if user_role.role:
            permissions['role_name'] = user_role.role.name
            permissions['can_download'] = user_role.can_download()
            permissions['can_print'] = user_role.can_print()
            permissions['can_export_excel'] = user_role.can_export_excel()
            permissions['can_export_pdf'] = user_role.can_export_pdf()
            
            module_codes = [code for code, name in ModulePermission.MODULE_CHOICES]
            for module_code in module_codes:
                permissions['can_view'][module_code] = user_role.can_view(module_code)
                permissions['can_add'][module_code] = user_role.can_add(module_code)
                permissions['can_edit'][module_code] = user_role.can_edit(module_code)
                permissions['can_delete'][module_code] = user_role.can_delete(module_code)
                permissions['can_print_module'][module_code] = user_role.can_print(module_code)
                permissions['can_pdf_module'][module_code] = user_role.can_export_pdf(module_code)
                permissions['can_excel_module'][module_code] = user_role.can_export_excel(module_code)
    except UserRole.DoesNotExist:
        pass
    
    return permissions
