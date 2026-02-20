"""
Filters for the accounts app.
"""

import django_filters
from django.contrib.auth import get_user_model

User = get_user_model()


class UserFilter(django_filters.FilterSet):
    """
    Filter for User model.
    """
    role = django_filters.CharFilter(field_name='role', lookup_expr='exact')
    is_active = django_filters.BooleanFilter(field_name='is_active')
    is_verified = django_filters.BooleanFilter(field_name='is_verified')
    department = django_filters.CharFilter(field_name='department', lookup_expr='icontains')
    date_joined_after = django_filters.DateFilter(field_name='date_joined', lookup_expr='gte')
    date_joined_before = django_filters.DateFilter(field_name='date_joined', lookup_expr='lte')
    
    class Meta:
        model = User
        fields = ['role', 'is_active', 'is_verified', 'department']
