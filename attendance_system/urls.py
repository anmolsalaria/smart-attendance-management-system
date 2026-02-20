"""
URL configuration for attendance_system project.
"""

from django.contrib import admin
from django.urls import path, include
from drf_spectacular.views import SpectacularAPIView, SpectacularSwaggerView, SpectacularRedocView

urlpatterns = [
    # Admin
    path('admin/', admin.site.urls),
    
    # API endpoints
    path('api/v1/', include([
        path('', include('accounts.urls', namespace='accounts')),
        path('', include('courses.urls', namespace='courses')),
        path('attendance/', include('attendance.urls', namespace='attendance')),
        path('reports/', include('reports.urls', namespace='reports')),
    ])),
    
    # API Documentation
    path('api/schema/', SpectacularAPIView.as_view(), name='schema'),
    path('api/docs/', SpectacularSwaggerView.as_view(url_name='schema'), name='swagger-ui'),
    path('api/redoc/', SpectacularRedocView.as_view(url_name='schema'), name='redoc'),
]

# Custom admin site header
admin.site.site_header = 'Smart Attendance Management System'
admin.site.site_title = 'Attendance Admin'
admin.site.index_title = 'Administration'
