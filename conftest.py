"""
Test configuration for the attendance system.
"""

import pytest
from django.contrib.auth import get_user_model
from rest_framework.test import APIClient
from rest_framework_simplejwt.tokens import RefreshToken


User = get_user_model()


@pytest.fixture
def api_client():
    """Return an API client instance."""
    return APIClient()


@pytest.fixture
def create_user():
    """Factory fixture for creating users."""
    def _create_user(
        email='test@example.com',
        password='testpass123',
        role='student',
        **kwargs
    ):
        user = User.objects.create_user(
            email=email,
            password=password,
            role=role,
            first_name=kwargs.get('first_name', 'Test'),
            last_name=kwargs.get('last_name', 'User'),
            **kwargs
        )
        return user
    return _create_user


@pytest.fixture
def student_user(create_user):
    """Create a student user."""
    return create_user(
        email='student@example.com',
        role='student',
        student_id='STU001'
    )


@pytest.fixture
def teacher_user(create_user):
    """Create a teacher user."""
    return create_user(
        email='teacher@example.com',
        role='teacher',
        employee_id='EMP001'
    )


@pytest.fixture
def admin_user(create_user):
    """Create an admin user."""
    return create_user(
        email='admin@example.com',
        role='admin',
        is_staff=True
    )


@pytest.fixture
def authenticated_student_client(api_client, student_user):
    """Return an authenticated API client for a student."""
    refresh = RefreshToken.for_user(student_user)
    api_client.credentials(HTTP_AUTHORIZATION=f'Bearer {refresh.access_token}')
    return api_client


@pytest.fixture
def authenticated_teacher_client(api_client, teacher_user):
    """Return an authenticated API client for a teacher."""
    refresh = RefreshToken.for_user(teacher_user)
    api_client.credentials(HTTP_AUTHORIZATION=f'Bearer {refresh.access_token}')
    return api_client


@pytest.fixture
def authenticated_admin_client(api_client, admin_user):
    """Return an authenticated API client for an admin."""
    refresh = RefreshToken.for_user(admin_user)
    api_client.credentials(HTTP_AUTHORIZATION=f'Bearer {refresh.access_token}')
    return api_client
