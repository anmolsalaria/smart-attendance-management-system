"""
Tests for the accounts app.
"""

import pytest
from django.urls import reverse
from rest_framework import status


@pytest.mark.django_db
class TestUserRegistration:
    """Tests for user registration."""
    
    def test_register_student_success(self, api_client):
        """Test successful student registration."""
        url = reverse('accounts:register')
        data = {
            'email': 'newstudent@example.com',
            'password': 'securepass123',
            'password_confirm': 'securepass123',
            'first_name': 'New',
            'last_name': 'Student',
            'role': 'student',
            'student_id': 'STU100',
        }
        
        response = api_client.post(url, data, format='json')
        
        assert response.status_code == status.HTTP_201_CREATED
        assert response.data['success'] is True
        assert 'tokens' in response.data['data']
        assert response.data['data']['user']['email'] == 'newstudent@example.com'
    
    def test_register_teacher_success(self, api_client):
        """Test successful teacher registration."""
        url = reverse('accounts:register')
        data = {
            'email': 'newteacher@example.com',
            'password': 'securepass123',
            'password_confirm': 'securepass123',
            'first_name': 'New',
            'last_name': 'Teacher',
            'role': 'teacher',
            'employee_id': 'EMP100',
        }
        
        response = api_client.post(url, data, format='json')
        
        assert response.status_code == status.HTTP_201_CREATED
        assert response.data['data']['user']['role'] == 'teacher'
    
    def test_register_password_mismatch(self, api_client):
        """Test registration fails with password mismatch."""
        url = reverse('accounts:register')
        data = {
            'email': 'test@example.com',
            'password': 'securepass123',
            'password_confirm': 'differentpass',
            'first_name': 'Test',
            'last_name': 'User',
            'role': 'student',
            'student_id': 'STU101',
        }
        
        response = api_client.post(url, data, format='json')
        
        assert response.status_code == status.HTTP_400_BAD_REQUEST
    
    def test_register_duplicate_email(self, api_client, student_user):
        """Test registration fails with duplicate email."""
        url = reverse('accounts:register')
        data = {
            'email': student_user.email,
            'password': 'securepass123',
            'password_confirm': 'securepass123',
            'first_name': 'Test',
            'last_name': 'User',
            'role': 'student',
            'student_id': 'STU102',
        }
        
        response = api_client.post(url, data, format='json')
        
        assert response.status_code == status.HTTP_400_BAD_REQUEST


@pytest.mark.django_db
class TestUserLogin:
    """Tests for user login."""
    
    def test_login_success(self, api_client, student_user):
        """Test successful login."""
        url = reverse('accounts:login')
        data = {
            'email': student_user.email,
            'password': 'testpass123',
        }
        
        response = api_client.post(url, data, format='json')
        
        assert response.status_code == status.HTTP_200_OK
        assert 'access' in response.data
        assert 'refresh' in response.data
        assert 'user' in response.data
    
    def test_login_invalid_credentials(self, api_client, student_user):
        """Test login fails with invalid credentials."""
        url = reverse('accounts:login')
        data = {
            'email': student_user.email,
            'password': 'wrongpassword',
        }
        
        response = api_client.post(url, data, format='json')
        
        assert response.status_code == status.HTTP_401_UNAUTHORIZED


@pytest.mark.django_db
class TestUserProfile:
    """Tests for user profile."""
    
    def test_get_profile_authenticated(self, authenticated_student_client):
        """Test getting profile for authenticated user."""
        url = reverse('accounts:profile')
        
        response = authenticated_student_client.get(url)
        
        assert response.status_code == status.HTTP_200_OK
        assert 'email' in response.data
    
    def test_get_profile_unauthenticated(self, api_client):
        """Test getting profile fails for unauthenticated user."""
        url = reverse('accounts:profile')
        
        response = api_client.get(url)
        
        assert response.status_code == status.HTTP_401_UNAUTHORIZED
    
    def test_update_profile(self, authenticated_student_client):
        """Test updating user profile."""
        url = reverse('accounts:profile')
        data = {
            'first_name': 'Updated',
            'last_name': 'Name',
        }
        
        response = authenticated_student_client.patch(url, data, format='json')
        
        assert response.status_code == status.HTTP_200_OK
        assert response.data['success'] is True


@pytest.mark.django_db
class TestChangePassword:
    """Tests for password change."""
    
    def test_change_password_success(self, authenticated_student_client):
        """Test successful password change."""
        url = reverse('accounts:change-password')
        data = {
            'old_password': 'testpass123',
            'new_password': 'newsecurepass123',
            'new_password_confirm': 'newsecurepass123',
        }
        
        response = authenticated_student_client.put(url, data, format='json')
        
        assert response.status_code == status.HTTP_200_OK
        assert response.data['success'] is True
    
    def test_change_password_wrong_old(self, authenticated_student_client):
        """Test password change fails with wrong old password."""
        url = reverse('accounts:change-password')
        data = {
            'old_password': 'wrongpassword',
            'new_password': 'newsecurepass123',
            'new_password_confirm': 'newsecurepass123',
        }
        
        response = authenticated_student_client.put(url, data, format='json')
        
        assert response.status_code == status.HTTP_400_BAD_REQUEST


@pytest.mark.django_db
class TestUserListView:
    """Tests for user listing."""
    
    def test_list_users_as_teacher(self, authenticated_teacher_client):
        """Test teacher can list users."""
        url = reverse('accounts:user-list')
        
        response = authenticated_teacher_client.get(url)
        
        assert response.status_code == status.HTTP_200_OK
    
    def test_list_users_as_student_forbidden(self, authenticated_student_client):
        """Test student cannot list users."""
        url = reverse('accounts:user-list')
        
        response = authenticated_student_client.get(url)
        
        assert response.status_code == status.HTTP_403_FORBIDDEN
