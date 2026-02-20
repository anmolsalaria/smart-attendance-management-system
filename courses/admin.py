"""
Admin configuration for the courses app.
"""

from django.contrib import admin
from .models import Course, CourseSchedule, Enrollment


class CourseScheduleInline(admin.TabularInline):
    """Inline admin for course schedules."""
    model = CourseSchedule
    extra = 1


@admin.register(Course)
class CourseAdmin(admin.ModelAdmin):
    """Admin configuration for Course model."""
    list_display = [
        'code', 'name', 'teacher', 'credits',
        'status', 'enrolled_count', 'max_students'
    ]
    list_filter = ['status', 'semester', 'academic_year', 'credits']
    search_fields = ['code', 'name', 'teacher__email', 'teacher__first_name']
    ordering = ['-created_at']
    
    inlines = [CourseScheduleInline]
    
    fieldsets = (
        (None, {
            'fields': ('code', 'name', 'description')
        }),
        ('Assignment', {
            'fields': ('teacher', 'credits', 'max_students')
        }),
        ('Schedule', {
            'fields': ('semester', 'academic_year', 'start_date', 'end_date')
        }),
        ('Status', {
            'fields': ('status',)
        }),
    )
    
    def enrolled_count(self, obj):
        return obj.enrolled_count
    enrolled_count.short_description = 'Enrolled'


@admin.register(Enrollment)
class EnrollmentAdmin(admin.ModelAdmin):
    """Admin configuration for Enrollment model."""
    list_display = [
        'student', 'course', 'status',
        'enrolled_at', 'grade'
    ]
    list_filter = ['status', 'course', 'enrolled_at']
    search_fields = [
        'student__email', 'student__first_name',
        'course__code', 'course__name'
    ]
    ordering = ['-enrolled_at']
    
    raw_id_fields = ['student', 'course']
    
    readonly_fields = ['enrolled_at', 'dropped_at', 'completed_at']
