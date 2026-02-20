"""
Models for the courses app.
"""

from django.db import models
from django.conf import settings
from django.core.validators import MinValueValidator, MaxValueValidator
from django.utils import timezone


class CourseStatus(models.TextChoices):
    """Course status choices."""
    ACTIVE = 'active', 'Active'
    INACTIVE = 'inactive', 'Inactive'
    COMPLETED = 'completed', 'Completed'
    ARCHIVED = 'archived', 'Archived'


class EnrollmentStatus(models.TextChoices):
    """Enrollment status choices."""
    PENDING = 'pending', 'Pending'
    ACTIVE = 'active', 'Active'
    DROPPED = 'dropped', 'Dropped'
    COMPLETED = 'completed', 'Completed'


class DayOfWeek(models.TextChoices):
    """Days of the week."""
    MONDAY = 'monday', 'Monday'
    TUESDAY = 'tuesday', 'Tuesday'
    WEDNESDAY = 'wednesday', 'Wednesday'
    THURSDAY = 'thursday', 'Thursday'
    FRIDAY = 'friday', 'Friday'
    SATURDAY = 'saturday', 'Saturday'
    SUNDAY = 'sunday', 'Sunday'


class Course(models.Model):
    """
    Course model representing a class/subject.
    """
    code = models.CharField(
        'course code',
        max_length=20,
        unique=True,
        db_index=True,
        help_text='Unique course code (e.g., CS101)'
    )
    name = models.CharField('course name', max_length=200)
    description = models.TextField('description', blank=True)
    
    teacher = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        related_name='taught_courses',
        limit_choices_to={'role': 'teacher'},
        help_text='Teacher assigned to this course'
    )
    
    credits = models.PositiveSmallIntegerField(
        'credits',
        default=3,
        validators=[MinValueValidator(1), MaxValueValidator(10)]
    )
    
    max_students = models.PositiveIntegerField(
        'maximum students',
        default=50,
        validators=[MinValueValidator(1)]
    )
    
    semester = models.CharField('semester', max_length=20, blank=True)
    academic_year = models.CharField('academic year', max_length=10, blank=True)
    
    status = models.CharField(
        'status',
        max_length=15,
        choices=CourseStatus.choices,
        default=CourseStatus.ACTIVE,
        db_index=True
    )
    
    start_date = models.DateField('start date', null=True, blank=True)
    end_date = models.DateField('end date', null=True, blank=True)
    
    # Timestamps
    created_at = models.DateTimeField('created at', auto_now_add=True)
    updated_at = models.DateTimeField('updated at', auto_now=True)
    
    class Meta:
        verbose_name = 'course'
        verbose_name_plural = 'courses'
        ordering = ['-created_at']
        indexes = [
            models.Index(fields=['code', 'status']),
            models.Index(fields=['teacher', 'status']),
        ]
    
    def __str__(self):
        return f"{self.code} - {self.name}"
    
    @property
    def enrolled_count(self):
        """Return the number of actively enrolled students."""
        return self.enrollments.filter(status=EnrollmentStatus.ACTIVE).count()
    
    @property
    def is_full(self):
        """Check if the course has reached maximum capacity."""
        return self.enrolled_count >= self.max_students
    
    @property
    def available_slots(self):
        """Return the number of available slots."""
        return max(0, self.max_students - self.enrolled_count)
    
    def get_enrolled_students(self):
        """Return all actively enrolled students."""
        return self.enrollments.filter(
            status=EnrollmentStatus.ACTIVE
        ).select_related('student')


class CourseSchedule(models.Model):
    """
    Course schedule model for defining class timings.
    """
    course = models.ForeignKey(
        Course,
        on_delete=models.CASCADE,
        related_name='schedules'
    )
    
    day_of_week = models.CharField(
        'day',
        max_length=10,
        choices=DayOfWeek.choices
    )
    
    start_time = models.TimeField('start time')
    end_time = models.TimeField('end time')
    
    room = models.CharField('room/location', max_length=50, blank=True)
    
    class Meta:
        verbose_name = 'course schedule'
        verbose_name_plural = 'course schedules'
        ordering = ['day_of_week', 'start_time']
        unique_together = ['course', 'day_of_week', 'start_time']
    
    def __str__(self):
        return f"{self.course.code} - {self.get_day_of_week_display()} {self.start_time}"


class Enrollment(models.Model):
    """
    Enrollment model representing student enrollment in a course.
    """
    student = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='enrollments',
        limit_choices_to={'role': 'student'}
    )
    
    course = models.ForeignKey(
        Course,
        on_delete=models.CASCADE,
        related_name='enrollments'
    )
    
    status = models.CharField(
        'status',
        max_length=15,
        choices=EnrollmentStatus.choices,
        default=EnrollmentStatus.PENDING,
        db_index=True
    )
    
    enrolled_at = models.DateTimeField('enrolled at', default=timezone.now)
    dropped_at = models.DateTimeField('dropped at', null=True, blank=True)
    completed_at = models.DateTimeField('completed at', null=True, blank=True)
    
    grade = models.CharField('grade', max_length=5, blank=True)
    
    # Timestamps
    created_at = models.DateTimeField('created at', auto_now_add=True)
    updated_at = models.DateTimeField('updated at', auto_now=True)
    
    class Meta:
        verbose_name = 'enrollment'
        verbose_name_plural = 'enrollments'
        ordering = ['-enrolled_at']
        unique_together = ['student', 'course']
        indexes = [
            models.Index(fields=['student', 'status']),
            models.Index(fields=['course', 'status']),
        ]
    
    def __str__(self):
        return f"{self.student.get_full_name()} - {self.course.code}"
    
    def drop(self):
        """Drop the enrollment."""
        self.status = EnrollmentStatus.DROPPED
        self.dropped_at = timezone.now()
        self.save()
    
    def complete(self, grade=None):
        """Mark the enrollment as completed."""
        self.status = EnrollmentStatus.COMPLETED
        self.completed_at = timezone.now()
        if grade:
            self.grade = grade
        self.save()
    
    def activate(self):
        """Activate a pending enrollment."""
        self.status = EnrollmentStatus.ACTIVE
        self.save()
