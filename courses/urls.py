"""
URL configuration for the courses app.
"""

from django.urls import path

from .views import (
    CourseListCreateView,
    CourseDetailView,
    CourseEnrolledStudentsView,
    EnrollmentListCreateView,
    EnrollmentDetailView,
    BulkEnrollmentView,
    MyCoursesView,
    SelfEnrollView,
)

app_name = 'courses'

urlpatterns = [
    # Course endpoints
    path('courses/', CourseListCreateView.as_view(), name='course-list'),
    path('courses/<int:pk>/', CourseDetailView.as_view(), name='course-detail'),
    path('courses/<int:course_id>/students/', CourseEnrolledStudentsView.as_view(), name='course-students'),
    path('courses/<int:course_id>/self-enroll/', SelfEnrollView.as_view(), name='self-enroll'),
    
    # Enrollment endpoints
    path('enrollments/', EnrollmentListCreateView.as_view(), name='enrollment-list'),
    path('enrollments/<int:pk>/', EnrollmentDetailView.as_view(), name='enrollment-detail'),
    path('enrollments/bulk/', BulkEnrollmentView.as_view(), name='bulk-enrollment'),
    
    # User-specific endpoints
    path('my-courses/', MyCoursesView.as_view(), name='my-courses'),
]
