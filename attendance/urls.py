"""
URL configuration for the attendance app.
"""

from django.urls import path

from .views import (
    AttendanceSessionListCreateView,
    AttendanceSessionDetailView,
    CloseSessionView,
    AttendanceRecordListView,
    MarkAttendanceView,
    BulkMarkAttendanceView,
    QuickAttendanceView,
    StudentAttendanceView,
    CourseAttendanceStatsView,
    StudentCourseAttendanceView,
    AttendanceSummaryListView,
    LowAttendanceView,
    AttendanceTrendsView,
    MyAttendanceView,
)

app_name = 'attendance'

urlpatterns = [
    # Session endpoints
    path('sessions/', AttendanceSessionListCreateView.as_view(), name='session-list'),
    path('sessions/<int:pk>/', AttendanceSessionDetailView.as_view(), name='session-detail'),
    path('sessions/<int:pk>/close/', CloseSessionView.as_view(), name='close-session'),
    
    # Attendance marking endpoints
    path('sessions/<int:session_id>/mark/', MarkAttendanceView.as_view(), name='mark-attendance'),
    path('mark-bulk/', BulkMarkAttendanceView.as_view(), name='bulk-mark-attendance'),
    path('quick-mark/', QuickAttendanceView.as_view(), name='quick-attendance'),
    
    # Record endpoints
    path('records/', AttendanceRecordListView.as_view(), name='record-list'),
    path('students/<int:student_id>/records/', StudentAttendanceView.as_view(), name='student-records'),
    
    # Statistics and analytics
    path('courses/<int:course_id>/stats/', CourseAttendanceStatsView.as_view(), name='course-stats'),
    path('courses/<int:course_id>/attendance/', StudentCourseAttendanceView.as_view(), name='course-attendance'),
    path('courses/<int:course_id>/students/<int:student_id>/', StudentCourseAttendanceView.as_view(), name='student-course-attendance'),
    path('courses/<int:course_id>/low-attendance/', LowAttendanceView.as_view(), name='low-attendance'),
    path('courses/<int:course_id>/trends/', AttendanceTrendsView.as_view(), name='attendance-trends'),
    
    # Summary endpoints
    path('summaries/', AttendanceSummaryListView.as_view(), name='summary-list'),
    
    # Current user endpoints
    path('my-attendance/', MyAttendanceView.as_view(), name='my-attendance'),
]
