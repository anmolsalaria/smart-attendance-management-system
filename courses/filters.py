"""
Filters for the courses app.
"""

import django_filters
from .models import Course, Enrollment


class CourseFilter(django_filters.FilterSet):
    """
    Filter for Course model.
    """
    code = django_filters.CharFilter(lookup_expr='icontains')
    name = django_filters.CharFilter(lookup_expr='icontains')
    teacher = django_filters.NumberFilter(field_name='teacher__id')
    teacher_name = django_filters.CharFilter(
        field_name='teacher__first_name',
        lookup_expr='icontains'
    )
    status = django_filters.CharFilter(lookup_expr='exact')
    semester = django_filters.CharFilter(lookup_expr='iexact')
    academic_year = django_filters.CharFilter(lookup_expr='exact')
    min_credits = django_filters.NumberFilter(field_name='credits', lookup_expr='gte')
    max_credits = django_filters.NumberFilter(field_name='credits', lookup_expr='lte')
    has_available_slots = django_filters.BooleanFilter(method='filter_available_slots')
    
    class Meta:
        model = Course
        fields = [
            'code', 'name', 'teacher', 'status',
            'semester', 'academic_year'
        ]
    
    def filter_available_slots(self, queryset, name, value):
        """Filter courses by availability."""
        if value:
            # Has available slots
            return queryset.filter(
                enrollments__status='active'
            ).annotate(
                enrolled=django_filters.Count('enrollments')
            ).filter(enrolled__lt=django_filters.F('max_students'))
        return queryset


class EnrollmentFilter(django_filters.FilterSet):
    """
    Filter for Enrollment model.
    """
    student = django_filters.NumberFilter(field_name='student__id')
    student_name = django_filters.CharFilter(
        field_name='student__first_name',
        lookup_expr='icontains'
    )
    course = django_filters.NumberFilter(field_name='course__id')
    course_code = django_filters.CharFilter(
        field_name='course__code',
        lookup_expr='icontains'
    )
    status = django_filters.CharFilter(lookup_expr='exact')
    enrolled_after = django_filters.DateFilter(
        field_name='enrolled_at',
        lookup_expr='gte'
    )
    enrolled_before = django_filters.DateFilter(
        field_name='enrolled_at',
        lookup_expr='lte'
    )
    
    class Meta:
        model = Enrollment
        fields = ['student', 'course', 'status']
