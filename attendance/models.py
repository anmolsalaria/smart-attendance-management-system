"""
Models for the attendance app.
"""

from django.db import models
from django.conf import settings
from django.core.validators import MinValueValidator, MaxValueValidator
from django.utils import timezone


class AttendanceStatus(models.TextChoices):
    """Attendance status choices."""
    PRESENT = 'present', 'Present'
    ABSENT = 'absent', 'Absent'
    LATE = 'late', 'Late'
    EXCUSED = 'excused', 'Excused'


class AttendanceSession(models.Model):
    """
    Attendance session model representing a class session for taking attendance.
    """
    course = models.ForeignKey(
        'courses.Course',
        on_delete=models.CASCADE,
        related_name='attendance_sessions'
    )
    
    date = models.DateField('session date', default=timezone.now)
    
    start_time = models.TimeField('start time', null=True, blank=True)
    end_time = models.TimeField('end time', null=True, blank=True)
    
    topic = models.CharField('topic/lecture', max_length=200, blank=True)
    notes = models.TextField('notes', blank=True)
    
    is_open = models.BooleanField(
        'is open',
        default=True,
        help_text='Whether attendance can still be marked for this session'
    )
    
    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        related_name='created_sessions'
    )
    
    # Timestamps
    created_at = models.DateTimeField('created at', auto_now_add=True)
    updated_at = models.DateTimeField('updated at', auto_now=True)
    
    class Meta:
        verbose_name = 'attendance session'
        verbose_name_plural = 'attendance sessions'
        ordering = ['-date', '-start_time']
        unique_together = ['course', 'date', 'start_time']
        indexes = [
            models.Index(fields=['course', 'date']),
            models.Index(fields=['date', 'is_open']),
        ]
    
    def __str__(self):
        return f"{self.course.code} - {self.date}"
    
    @property
    def attendance_count(self):
        """Return total attendance records for this session."""
        return self.records.count()
    
    @property
    def present_count(self):
        """Return count of students marked present or late."""
        return self.records.filter(
            status__in=[AttendanceStatus.PRESENT, AttendanceStatus.LATE]
        ).count()
    
    @property
    def absent_count(self):
        """Return count of students marked absent."""
        return self.records.filter(status=AttendanceStatus.ABSENT).count()
    
    def close_session(self):
        """Close the attendance session."""
        self.is_open = False
        self.save()


class AttendanceRecord(models.Model):
    """
    Attendance record model representing a student's attendance for a session.
    """
    session = models.ForeignKey(
        AttendanceSession,
        on_delete=models.CASCADE,
        related_name='records'
    )
    
    student = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='attendance_records',
        limit_choices_to={'role': 'student'}
    )
    
    status = models.CharField(
        'status',
        max_length=10,
        choices=AttendanceStatus.choices,
        default=AttendanceStatus.ABSENT,
        db_index=True
    )
    
    marked_at = models.DateTimeField('marked at', default=timezone.now)
    
    marked_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        related_name='marked_attendance'
    )
    
    remarks = models.CharField('remarks', max_length=255, blank=True)
    
    # For late arrivals
    minutes_late = models.PositiveSmallIntegerField(
        'minutes late',
        default=0,
        validators=[MaxValueValidator(120)]
    )
    
    # Timestamps
    created_at = models.DateTimeField('created at', auto_now_add=True)
    updated_at = models.DateTimeField('updated at', auto_now=True)
    
    class Meta:
        verbose_name = 'attendance record'
        verbose_name_plural = 'attendance records'
        ordering = ['-session__date', 'student__last_name']
        unique_together = ['session', 'student']
        indexes = [
            models.Index(fields=['student', 'status']),
            models.Index(fields=['session', 'status']),
        ]
    
    def __str__(self):
        return f"{self.student.get_full_name()} - {self.session} - {self.status}"
    
    @property
    def course(self):
        """Return the course for this attendance record."""
        return self.session.course
    
    @property
    def is_counted_as_present(self):
        """Check if this status counts towards attendance percentage."""
        return self.status in [AttendanceStatus.PRESENT, AttendanceStatus.LATE, AttendanceStatus.EXCUSED]


class AttendanceSummary(models.Model):
    """
    Cached attendance summary for performance optimization.
    Updated periodically or on significant changes.
    """
    student = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='attendance_summaries'
    )
    
    course = models.ForeignKey(
        'courses.Course',
        on_delete=models.CASCADE,
        related_name='attendance_summaries'
    )
    
    total_sessions = models.PositiveIntegerField('total sessions', default=0)
    present_count = models.PositiveIntegerField('present count', default=0)
    absent_count = models.PositiveIntegerField('absent count', default=0)
    late_count = models.PositiveIntegerField('late count', default=0)
    excused_count = models.PositiveIntegerField('excused count', default=0)
    
    attendance_percentage = models.DecimalField(
        'attendance percentage',
        max_digits=5,
        decimal_places=2,
        default=0,
        validators=[MinValueValidator(0), MaxValueValidator(100)]
    )
    
    last_updated = models.DateTimeField('last updated', auto_now=True)
    
    class Meta:
        verbose_name = 'attendance summary'
        verbose_name_plural = 'attendance summaries'
        unique_together = ['student', 'course']
        indexes = [
            models.Index(fields=['student', 'attendance_percentage']),
            models.Index(fields=['course', 'attendance_percentage']),
        ]
    
    def __str__(self):
        return f"{self.student.get_full_name()} - {self.course.code}: {self.attendance_percentage}%"
    
    def update_summary(self):
        """
        Recalculate the attendance summary from records.
        """
        records = AttendanceRecord.objects.filter(
            student=self.student,
            session__course=self.course
        )
        
        self.total_sessions = records.count()
        self.present_count = records.filter(status=AttendanceStatus.PRESENT).count()
        self.absent_count = records.filter(status=AttendanceStatus.ABSENT).count()
        self.late_count = records.filter(status=AttendanceStatus.LATE).count()
        self.excused_count = records.filter(status=AttendanceStatus.EXCUSED).count()
        
        # Calculate percentage (present + late + excused counts as attended)
        attended = self.present_count + self.late_count + self.excused_count
        if self.total_sessions > 0:
            self.attendance_percentage = (attended / self.total_sessions) * 100
        else:
            self.attendance_percentage = 0
        
        self.save()
        return self
