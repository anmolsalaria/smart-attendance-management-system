"""
Admin configuration for the attendance app.
"""

from django.contrib import admin
from .models import AttendanceSession, AttendanceRecord, AttendanceSummary


class AttendanceRecordInline(admin.TabularInline):
    """Inline admin for attendance records."""
    model = AttendanceRecord
    extra = 0
    raw_id_fields = ['student', 'marked_by']
    readonly_fields = ['marked_at', 'created_at']


@admin.register(AttendanceSession)
class AttendanceSessionAdmin(admin.ModelAdmin):
    """Admin configuration for AttendanceSession model."""
    list_display = [
        'course', 'date', 'start_time', 'is_open',
        'present_count', 'absent_count', 'created_by'
    ]
    list_filter = ['is_open', 'date', 'course']
    search_fields = ['course__code', 'course__name', 'topic']
    ordering = ['-date', '-start_time']
    date_hierarchy = 'date'
    
    inlines = [AttendanceRecordInline]
    
    fieldsets = (
        (None, {
            'fields': ('course', 'date', 'start_time', 'end_time')
        }),
        ('Details', {
            'fields': ('topic', 'notes')
        }),
        ('Status', {
            'fields': ('is_open', 'created_by')
        }),
    )
    
    raw_id_fields = ['course', 'created_by']
    readonly_fields = ['created_at', 'updated_at']
    
    def present_count(self, obj):
        return obj.present_count
    present_count.short_description = 'Present'
    
    def absent_count(self, obj):
        return obj.absent_count
    absent_count.short_description = 'Absent'


@admin.register(AttendanceRecord)
class AttendanceRecordAdmin(admin.ModelAdmin):
    """Admin configuration for AttendanceRecord model."""
    list_display = [
        'student', 'session', 'status',
        'marked_at', 'marked_by'
    ]
    list_filter = ['status', 'session__date', 'session__course']
    search_fields = [
        'student__email', 'student__first_name',
        'session__course__code'
    ]
    ordering = ['-session__date', 'student__last_name']
    
    raw_id_fields = ['session', 'student', 'marked_by']
    readonly_fields = ['marked_at', 'created_at', 'updated_at']


@admin.register(AttendanceSummary)
class AttendanceSummaryAdmin(admin.ModelAdmin):
    """Admin configuration for AttendanceSummary model."""
    list_display = [
        'student', 'course', 'attendance_percentage',
        'total_sessions', 'present_count', 'absent_count'
    ]
    list_filter = ['course', 'attendance_percentage']
    search_fields = ['student__email', 'student__first_name', 'course__code']
    ordering = ['course', '-attendance_percentage']
    
    raw_id_fields = ['student', 'course']
    readonly_fields = ['last_updated']
    
    actions = ['update_summaries']
    
    def update_summaries(self, request, queryset):
        for summary in queryset:
            summary.update_summary()
        self.message_user(request, f'Updated {queryset.count()} summaries.')
    update_summaries.short_description = 'Recalculate selected summaries'
