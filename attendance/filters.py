"""
Filters for the attendance app.
"""

import django_filters
from .models import AttendanceSession, AttendanceRecord


class AttendanceSessionFilter(django_filters.FilterSet):
    """
    Filter for AttendanceSession model.
    """
    course = django_filters.NumberFilter(field_name='course__id')
    course_code = django_filters.CharFilter(field_name='course__code', lookup_expr='iexact')
    date = django_filters.DateFilter()
    date_from = django_filters.DateFilter(field_name='date', lookup_expr='gte')
    date_to = django_filters.DateFilter(field_name='date', lookup_expr='lte')
    is_open = django_filters.BooleanFilter()
    created_by = django_filters.NumberFilter(field_name='created_by__id')
    
    class Meta:
        model = AttendanceSession
        fields = ['course', 'date', 'is_open']


class AttendanceRecordFilter(django_filters.FilterSet):
    """
    Filter for AttendanceRecord model.
    """
    session = django_filters.NumberFilter(field_name='session__id')
    student = django_filters.NumberFilter(field_name='student__id')
    student_name = django_filters.CharFilter(
        field_name='student__first_name',
        lookup_expr='icontains'
    )
    status = django_filters.CharFilter(lookup_expr='exact')
    course = django_filters.NumberFilter(field_name='session__course__id')
    date = django_filters.DateFilter(field_name='session__date')
    date_from = django_filters.DateFilter(field_name='session__date', lookup_expr='gte')
    date_to = django_filters.DateFilter(field_name='session__date', lookup_expr='lte')
    
    class Meta:
        model = AttendanceRecord
        fields = ['session', 'student', 'status']
