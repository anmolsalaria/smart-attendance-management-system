"""
Tests for the attendance app.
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
class TestAttendanceSession:
    """Tests for attendance sessions."""
    
    def test_list_sessions(self, authenticated_teacher_client, attendance_session):
        """Test listing attendance sessions."""
        url = reverse('attendance:session-list')
        
        response = authenticated_teacher_client.get(url)
        
        assert response.status_code == status.HTTP_200_OK
    
    def test_create_session(self, authenticated_teacher_client, course):
        """Test creating an attendance session."""
        url = reverse('attendance:session-list')
        data = {
            'course': course.id,
            'date': timezone.now().date().isoformat(),
            'topic': 'Introduction Lecture',
        }
        
        response = authenticated_teacher_client.post(url, data, format='json')
        
        assert response.status_code == status.HTTP_201_CREATED
        assert response.data['success'] is True
    
    def test_get_session_detail(self, authenticated_teacher_client, attendance_session):
        """Test getting session details."""
        url = reverse('attendance:session-detail', kwargs={'pk': attendance_session.id})
        
        response = authenticated_teacher_client.get(url)
        
        assert response.status_code == status.HTTP_200_OK


@pytest.mark.django_db
class TestMarkAttendance:
    """Tests for marking attendance."""
    
    def test_mark_single_attendance(self, authenticated_teacher_client, attendance_session, enrollment, student_user):
        """Test marking attendance for a single student."""
        url = reverse('attendance:mark-attendance', kwargs={'session_id': attendance_session.id})
        data = {
            'student': student_user.id,
            'status': 'present',
        }
        
        response = authenticated_teacher_client.post(url, data, format='json')
        
        assert response.status_code in [status.HTTP_200_OK, status.HTTP_201_CREATED]
        assert response.data['success'] is True
    
    def test_bulk_mark_attendance(self, authenticated_teacher_client, attendance_session, enrollment, student_user):
        """Test bulk marking attendance."""
        url = reverse('attendance:bulk-mark-attendance')
        data = {
            'session_id': attendance_session.id,
            'attendance': [
                {'student_id': str(student_user.id), 'status': 'present'},
            ]
        }
        
        response = authenticated_teacher_client.post(url, data, format='json')
        
        assert response.status_code == status.HTTP_200_OK
        assert response.data['success'] is True
    
    def test_student_cannot_mark_attendance(self, authenticated_student_client, attendance_session, student_user):
        """Test student cannot mark attendance."""
        url = reverse('attendance:mark-attendance', kwargs={'session_id': attendance_session.id})
        data = {
            'student': student_user.id,
            'status': 'present',
        }
        
        response = authenticated_student_client.post(url, data, format='json')
        
        assert response.status_code == status.HTTP_403_FORBIDDEN


@pytest.mark.django_db
class TestAttendanceRecords:
    """Tests for attendance records."""
    
    def test_list_records(self, authenticated_teacher_client, attendance_record):
        """Test listing attendance records."""
        url = reverse('attendance:record-list')
        
        response = authenticated_teacher_client.get(url)
        
        assert response.status_code == status.HTTP_200_OK
    
    def test_student_sees_own_records(self, authenticated_student_client, attendance_record):
        """Test student can see their own attendance records."""
        url = reverse('attendance:record-list')
        
        response = authenticated_student_client.get(url)
        
        assert response.status_code == status.HTTP_200_OK


@pytest.mark.django_db
class TestMyAttendance:
    """Tests for my attendance endpoint."""
    
    def test_get_my_attendance(self, authenticated_student_client, attendance_record, enrollment):
        """Test student can get their attendance summary."""
        url = reverse('attendance:my-attendance')
        
        response = authenticated_student_client.get(url)
        
        assert response.status_code == status.HTTP_200_OK
        assert response.data['success'] is True
        assert 'courses' in response.data['data']


@pytest.mark.django_db
class TestCourseAttendanceStats:
    """Tests for course attendance statistics."""
    
    def test_get_course_stats(self, authenticated_teacher_client, course, attendance_record):
        """Test getting course attendance statistics."""
        url = reverse('attendance:course-stats', kwargs={'course_id': course.id})
        
        response = authenticated_teacher_client.get(url)
        
        assert response.status_code == status.HTTP_200_OK
        assert response.data['success'] is True


@pytest.mark.django_db
class TestCloseSession:
    """Tests for closing attendance session."""
    
    def test_close_session(self, authenticated_teacher_client, attendance_session):
        """Test closing an attendance session."""
        url = reverse('attendance:close-session', kwargs={'pk': attendance_session.id})
        
        response = authenticated_teacher_client.post(url)
        
        assert response.status_code == status.HTTP_200_OK
        assert response.data['success'] is True
        
        attendance_session.refresh_from_db()
        assert attendance_session.is_open is False
