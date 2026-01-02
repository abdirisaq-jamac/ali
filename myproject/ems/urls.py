from django.urls import path
from . import views

urlpatterns = [
    # Dashboard
    path('', views.dashboard, name='dashboard'),
    
    # Employee URLs
    path('employees/', views.employee_list, name='employee_list'),
    path('employees/create/', views.employee_create, name='employee_create'),
    path('employees/<int:pk>/', views.employee_detail, name='employee_detail'),
    path('employees/<int:pk>/update/', views.employee_update, name='employee_update'),
    path('employees/<int:pk>/delete/', views.employee_delete, name='employee_delete'),
    path('employees/<int:pk>/export/pdf/', views.employee_export_pdf, name='employee_export_pdf'),
    path('employees/<int:pk>/export/excel/', views.employee_export_excel, name='employee_export_excel'),
    
    # Attendance URLs
    path('attendance/', views.attendance_list, name='attendance_list'),
    path('attendance/create/', views.attendance_create, name='attendance_create'),
    path('attendance/<int:pk>/', views.attendance_detail, name='attendance_detail'),
    path('attendance/<int:pk>/update/', views.attendance_update, name='attendance_update'),
    path('attendance/<int:pk>/delete/', views.attendance_delete, name='attendance_delete'),
    path('attendance/bulk-delete/', views.attendance_bulk_delete, name='attendance_bulk_delete'),
    path('attendance/<int:pk>/export/pdf/', views.attendance_export_pdf, name='attendance_export_pdf'),
    path('attendance/<int:pk>/export/excel/', views.attendance_export_excel, name='attendance_export_excel'),
    
    # Weekly Attendance Tracking URLs
    path('weekly-attendance/', views.weekly_attendance_view, name='weekly_attendance'),
    path('weekly-attendance/employee/<int:pk>/', views.employee_weekly_detail, name='employee_weekly_detail'),
    
    # Monthly Attendance Tracking URLs
    path('monthly-attendance/', views.monthly_attendance_view, name='monthly_attendance'),
    path('monthly-attendance/employee/<int:pk>/', views.employee_monthly_detail, name='employee_monthly_detail'),
    
    # Yearly Attendance Tracking URLs
    path('yearly-attendance/', views.yearly_attendance_view, name='yearly_attendance'),
    path('yearly-attendance/employee/<int:pk>/', views.employee_yearly_detail, name='employee_yearly_detail'),




    
    # Report URLs
    path('reports/', views.report_view, name='report'),
    path('reports/create/', views.report_create, name='report_create'),
    path('reports/<int:pk>/', views.report_detail, name='report_detail'),
    path('reports/<int:pk>/edit/', views.report_edit, name='report_edit'),
    path('reports/<int:pk>/delete/', views.report_delete, name='report_delete'),
    path('reports/export/pdf/', views.export_pdf, name='export_pdf'),
    path('reports/export/excel/', views.export_excel, name='export_excel'),
    
    # Profile URLs
    path('profile/', views.profile_view, name='profile'),
    
    # User Management URLs
    path('users/', views.user_list, name='user_list'),
    path('users/create/', views.user_create, name='user_create'),
    path('users/<int:pk>/update/', views.user_update, name='user_update'),
    path('users/<int:pk>/permissions/', views.user_permissions, name='user_permissions'),
    path('users/<int:pk>/password/', views.user_password_change, name='user_password_change'),
    path('users/<int:pk>/delete/', views.user_delete, name='user_delete'),
    
    # AJAX/API URLs
    path('api/employee/<int:pk>/', views.get_employee_info, name='get_employee_info'),
    
    # Role Management URLs
    path('roles/', views.role_list, name='role_list'),
    path('roles/create/', views.role_create, name='role_create'),
    path('roles/<int:pk>/update/', views.role_update, name='role_update'),
    path('roles/<int:pk>/delete/', views.role_delete, name='role_delete'),
    path('roles/<int:pk>/permissions/', views.role_permissions, name='role_permissions'),
]
