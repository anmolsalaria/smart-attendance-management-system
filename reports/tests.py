"""
Tests for the reports app.
"""

import pytest
from django.urls import reverse
from django.utils import timezone
from rest_framework import status

from courses.models import Course, Enrollment
from attendance.models import AttendanceSession, AttendanceRecord


@pytest.fixture
def course(teacher_user):
    """Create a test course."""
    return Course.objects.create(
        code='CS101',
        name='Introduction to Computer Science',
        teacher=teacher_user,
        credits=3,
        max_students=30,
        status='active'
    )


@pytest.fixture
def enrollment(course, student_user):
    """Create a test enrollment."""
    return Enrollment.objects.create(
        student=student_user,
        course=course,
        status='active'
    )


@pytest.fixture
def attendance_session(course, teacher_user):
    """Create a test attendance session."""
    return AttendanceSession.objects.create(
        course=course,
        date=timezone.now().date(),
        created_by=teacher_user,
        is_open=True
    )


@pytest.fixture
def attendance_record(attendance_session, student_user, teacher_user):
    """Create a test attendance record."""
    return AttendanceRecord.objects.create(
        session=attendance_session,
        student=student_user,
        status='present',
        marked_by=teacher_user
    )


@pytest.mark.django_db
class TestDashboard:
    """Tests for dashboard."""
    
    def test_student_dashboard(self, authenticated_student_client, enrollment):
        """Test student dashboard."""
        url = reverse('reports:dashboard')
        
        response = authenticated_student_client.get(url)
        
        assert response.status_code == status.HTTP_200_OK
        assert response.data['success'] is True
        assert 'total_courses' in response.data['data']
    
    def test_teacher_dashboard(self, authenticated_teacher_client, course):
        """Test teacher dashboard."""
        url = reverse('reports:dashboard')
        
        response = authenticated_teacher_client.get(url)
        
        assert response.status_code == status.HTTP_200_OK
        assert response.data['success'] is True


@pytest.mark.django_db
class TestMonthlyReport:
    """Tests for monthly reports."""
    
    def test_get_monthly_report(self, authenticated_teacher_client, course, attendance_record):
        """Test getting monthly report."""
        url = reverse('reports:monthly-report', kwargs={'course_id': course.id})
        
        response = authenticated_teacher_client.get(url)
        
        assert response.status_code == status.HTTP_200_OK
        assert response.data['success'] is True


@pytest.mark.django_db
class TestCSVExport:
    """Tests for CSV export."""
    
    def test_export_course_attendance(self, authenticated_teacher_client, course, attendance_record):
        """Test exporting course attendance as CSV."""
        url = reverse('reports:export-course-attendance', kwargs={'course_id': course.id})
        
        response = authenticated_teacher_client.get(url)
        
        assert response.status_code == status.HTTP_200_OK
        assert response['Content-Type'] == 'text/csv'
    
    def test_export_my_attendance(self, authenticated_student_client, enrollment, attendance_record):
        """Test student can export their own attendance."""
        url = reverse('reports:export-my-attendance')
        
        response = authenticated_student_client.get(url)
        
        assert response.status_code == status.HTTP_200_OK
        assert response['Content-Type'] == 'text/csv'
    
    def test_export_monthly_report(self, authenticated_teacher_client, course, attendance_record):
        """Test exporting monthly report as CSV."""
        url = reverse('reports:export-monthly', kwargs={'course_id': course.id})
        
        response = authenticated_teacher_client.get(url)
        
        assert response.status_code == status.HTTP_200_OK
        assert response['Content-Type'] == 'text/csv'
    
    def test_export_session_attendance(self, authenticated_teacher_client, attendance_session, attendance_record):
        """Test exporting session attendance as CSV."""
        url = reverse('reports:export-session', kwargs={'session_id': attendance_session.id})
        
        response = authenticated_teacher_client.get(url)
        
        assert response.status_code == status.HTTP_200_OK
        assert response['Content-Type'] == 'text/csv'
