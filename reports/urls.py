"""
URL configuration for the reports app.
"""

from django.urls import path

from .views import (
    ExportCourseAttendanceView,
    ExportStudentAttendanceView,
    ExportMonthlyReportView,
    ExportLowAttendanceReportView,
    ExportSessionAttendanceView,
    MonthlyReportView,
    WeeklyReportView,
    DashboardStatsView,
)

app_name = 'reports'

urlpatterns = [
    # CSV Export endpoints
    path('export/courses/<int:course_id>/attendance/', ExportCourseAttendanceView.as_view(), name='export-course-attendance'),
    path('export/students/<int:student_id>/attendance/', ExportStudentAttendanceView.as_view(), name='export-student-attendance'),
    path('export/my-attendance/', ExportStudentAttendanceView.as_view(), name='export-my-attendance'),
    path('export/courses/<int:course_id>/monthly/', ExportMonthlyReportView.as_view(), name='export-monthly'),
    path('export/courses/<int:course_id>/low-attendance/', ExportLowAttendanceReportView.as_view(), name='export-low-attendance'),
    path('export/sessions/<int:session_id>/', ExportSessionAttendanceView.as_view(), name='export-session'),
    
    # JSON Report endpoints
    path('courses/<int:course_id>/monthly/', MonthlyReportView.as_view(), name='monthly-report'),
    path('courses/<int:course_id>/weekly/', WeeklyReportView.as_view(), name='weekly-report'),
    
    # Dashboard
    path('dashboard/', DashboardStatsView.as_view(), name='dashboard'),
]
