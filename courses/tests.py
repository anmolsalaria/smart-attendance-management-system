"""
Tests for the courses app.
"""

import pytest
from django.urls import reverse
from rest_framework import status

from courses.models import Course, Enrollment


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


@pytest.mark.django_db
class TestCourseList:
    """Tests for course listing."""
    
    def test_list_courses_authenticated(self, authenticated_student_client, course):
        """Test listing courses for authenticated user."""
        url = reverse('courses:course-list')
        
        response = authenticated_student_client.get(url)
        
        assert response.status_code == status.HTTP_200_OK
    
    def test_list_courses_unauthenticated(self, api_client):
        """Test listing courses fails for unauthenticated user."""
        url = reverse('courses:course-list')
        
        response = api_client.get(url)
        
        assert response.status_code == status.HTTP_401_UNAUTHORIZED


@pytest.mark.django_db
class TestCourseCreate:
    """Tests for course creation."""
    
    def test_create_course_as_teacher(self, authenticated_teacher_client, teacher_user):
        """Test teacher can create a course."""
        url = reverse('courses:course-list')
        data = {
            'code': 'CS102',
            'name': 'Data Structures',
            'teacher': teacher_user.id,
            'credits': 3,
            'max_students': 25,
        }
        
        response = authenticated_teacher_client.post(url, data, format='json')
        
        assert response.status_code == status.HTTP_201_CREATED
        assert response.data['success'] is True
        assert response.data['data']['code'] == 'CS102'
    
    def test_create_course_as_student_forbidden(self, authenticated_student_client, teacher_user):
        """Test student cannot create a course."""
        url = reverse('courses:course-list')
        data = {
            'code': 'CS103',
            'name': 'Algorithms',
            'teacher': teacher_user.id,
            'credits': 3,
        }
        
        response = authenticated_student_client.post(url, data, format='json')
        
        assert response.status_code == status.HTTP_403_FORBIDDEN


@pytest.mark.django_db
class TestCourseDetail:
    """Tests for course detail."""
    
    def test_get_course_detail(self, authenticated_student_client, course):
        """Test getting course details."""
        url = reverse('courses:course-detail', kwargs={'pk': course.id})
        
        response = authenticated_student_client.get(url)
        
        assert response.status_code == status.HTTP_200_OK
        assert response.data['code'] == course.code


@pytest.mark.django_db
class TestEnrollment:
    """Tests for enrollment."""
    
    def test_list_enrollments(self, authenticated_student_client, enrollment):
        """Test listing enrollments."""
        url = reverse('courses:enrollment-list')
        
        response = authenticated_student_client.get(url)
        
        assert response.status_code == status.HTTP_200_OK
    
    def test_self_enroll(self, authenticated_student_client, course, student_user):
        """Test student can self-enroll in a course."""
        # Delete existing enrollment if any
        Enrollment.objects.filter(student=student_user, course=course).delete()
        
        url = reverse('courses:self-enroll', kwargs={'course_id': course.id})
        
        response = authenticated_student_client.post(url)
        
        assert response.status_code == status.HTTP_201_CREATED
        assert response.data['success'] is True


@pytest.mark.django_db
class TestMyCourses:
    """Tests for my courses endpoint."""
    
    def test_get_my_courses_as_student(self, authenticated_student_client, enrollment):
        """Test student can get their enrolled courses."""
        url = reverse('courses:my-courses')
        
        response = authenticated_student_client.get(url)
        
        assert response.status_code == status.HTTP_200_OK
    
    def test_get_my_courses_as_teacher(self, authenticated_teacher_client, course):
        """Test teacher can get their taught courses."""
        url = reverse('courses:my-courses')
        
        response = authenticated_teacher_client.get(url)
        
        assert response.status_code == status.HTTP_200_OK
