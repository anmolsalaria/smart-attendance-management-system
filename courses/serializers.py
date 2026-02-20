"""
Serializers for the courses app.
"""

from rest_framework import serializers
from django.contrib.auth import get_user_model
from django.utils import timezone

from .models import Course, CourseSchedule, Enrollment, CourseStatus, EnrollmentStatus

User = get_user_model()


class CourseScheduleSerializer(serializers.ModelSerializer):
    """
    Serializer for course schedules.
    """
    day_display = serializers.CharField(source='get_day_of_week_display', read_only=True)
    
    class Meta:
        model = CourseSchedule
        fields = [
            'id', 'day_of_week', 'day_display',
            'start_time', 'end_time', 'room'
        ]


class CourseListSerializer(serializers.ModelSerializer):
    """
    Lightweight serializer for listing courses.
    """
    teacher_name = serializers.CharField(source='teacher.get_full_name', read_only=True)
    enrolled_count = serializers.IntegerField(read_only=True)
    available_slots = serializers.IntegerField(read_only=True)
    
    class Meta:
        model = Course
        fields = [
            'id', 'code', 'name', 'teacher_name',
            'credits', 'status', 'enrolled_count',
            'max_students', 'available_slots'
        ]


class CourseDetailSerializer(serializers.ModelSerializer):
    """
    Detailed serializer for course information.
    """
    teacher_name = serializers.CharField(source='teacher.get_full_name', read_only=True)
    teacher_email = serializers.CharField(source='teacher.email', read_only=True)
    enrolled_count = serializers.IntegerField(read_only=True)
    available_slots = serializers.IntegerField(read_only=True)
    is_full = serializers.BooleanField(read_only=True)
    schedules = CourseScheduleSerializer(many=True, read_only=True)
    
    class Meta:
        model = Course
        fields = [
            'id', 'code', 'name', 'description',
            'teacher', 'teacher_name', 'teacher_email',
            'credits', 'max_students', 'enrolled_count',
            'available_slots', 'is_full',
            'semester', 'academic_year', 'status',
            'start_date', 'end_date', 'schedules',
            'created_at', 'updated_at'
        ]
        read_only_fields = ['created_at', 'updated_at']


class CourseCreateUpdateSerializer(serializers.ModelSerializer):
    """
    Serializer for creating and updating courses.
    """
    schedules = CourseScheduleSerializer(many=True, required=False)
    
    class Meta:
        model = Course
        fields = [
            'code', 'name', 'description', 'teacher',
            'credits', 'max_students', 'semester',
            'academic_year', 'status', 'start_date',
            'end_date', 'schedules'
        ]
    
    def validate_teacher(self, value):
        """Ensure the assigned teacher has the teacher role."""
        if not value.is_teacher:
            raise serializers.ValidationError(
                'The assigned user must have a teacher role.'
            )
        return value
    
    def validate(self, attrs):
        """Validate date range."""
        start_date = attrs.get('start_date')
        end_date = attrs.get('end_date')
        
        if start_date and end_date and start_date > end_date:
            raise serializers.ValidationError({
                'end_date': 'End date must be after start date.'
            })
        
        return attrs
    
    def create(self, validated_data):
        schedules_data = validated_data.pop('schedules', [])
        course = Course.objects.create(**validated_data)
        
        for schedule_data in schedules_data:
            CourseSchedule.objects.create(course=course, **schedule_data)
        
        return course
    
    def update(self, instance, validated_data):
        schedules_data = validated_data.pop('schedules', None)
        
        # Update course fields
        for attr, value in validated_data.items():
            setattr(instance, attr, value)
        instance.save()
        
        # Update schedules if provided
        if schedules_data is not None:
            instance.schedules.all().delete()
            for schedule_data in schedules_data:
                CourseSchedule.objects.create(course=instance, **schedule_data)
        
        return instance


class EnrollmentListSerializer(serializers.ModelSerializer):
    """
    Serializer for listing enrollments.
    """
    student_name = serializers.CharField(source='student.get_full_name', read_only=True)
    student_id = serializers.CharField(source='student.student_id', read_only=True)
    course_code = serializers.CharField(source='course.code', read_only=True)
    course_name = serializers.CharField(source='course.name', read_only=True)
    
    class Meta:
        model = Enrollment
        fields = [
            'id', 'student', 'student_name', 'student_id',
            'course', 'course_code', 'course_name',
            'status', 'enrolled_at'
        ]


class EnrollmentDetailSerializer(serializers.ModelSerializer):
    """
    Detailed serializer for enrollment information.
    """
    student_name = serializers.CharField(source='student.get_full_name', read_only=True)
    student_email = serializers.CharField(source='student.email', read_only=True)
    student_id_number = serializers.CharField(source='student.student_id', read_only=True)
    course_code = serializers.CharField(source='course.code', read_only=True)
    course_name = serializers.CharField(source='course.name', read_only=True)
    teacher_name = serializers.CharField(source='course.teacher.get_full_name', read_only=True)
    
    class Meta:
        model = Enrollment
        fields = [
            'id', 'student', 'student_name', 'student_email',
            'student_id_number', 'course', 'course_code',
            'course_name', 'teacher_name', 'status', 'grade',
            'enrolled_at', 'dropped_at', 'completed_at',
            'created_at', 'updated_at'
        ]
        read_only_fields = ['created_at', 'updated_at']


class EnrollmentCreateSerializer(serializers.ModelSerializer):
    """
    Serializer for creating enrollments.
    """
    
    class Meta:
        model = Enrollment
        fields = ['student', 'course']
    
    def validate_student(self, value):
        """Ensure the user is a student."""
        if not value.is_student:
            raise serializers.ValidationError(
                'Only students can be enrolled in courses.'
            )
        return value
    
    def validate(self, attrs):
        """Validate enrollment constraints."""
        student = attrs.get('student')
        course = attrs.get('course')
        
        # Check if already enrolled
        if Enrollment.objects.filter(
            student=student,
            course=course,
            status__in=[EnrollmentStatus.PENDING, EnrollmentStatus.ACTIVE]
        ).exists():
            raise serializers.ValidationError(
                'Student is already enrolled or has a pending enrollment in this course.'
            )
        
        # Check if course is full
        if course.is_full:
            raise serializers.ValidationError(
                'This course is full. No more enrollments are allowed.'
            )
        
        # Check if course is active
        if course.status != CourseStatus.ACTIVE:
            raise serializers.ValidationError(
                'Cannot enroll in an inactive or completed course.'
            )
        
        return attrs


class EnrollmentUpdateSerializer(serializers.ModelSerializer):
    """
    Serializer for updating enrollment status.
    """
    
    class Meta:
        model = Enrollment
        fields = ['status', 'grade']
    
    def validate_status(self, value):
        """Validate status transitions."""
        instance = self.instance
        
        # Define valid transitions
        valid_transitions = {
            EnrollmentStatus.PENDING: [EnrollmentStatus.ACTIVE, EnrollmentStatus.DROPPED],
            EnrollmentStatus.ACTIVE: [EnrollmentStatus.DROPPED, EnrollmentStatus.COMPLETED],
            EnrollmentStatus.DROPPED: [],
            EnrollmentStatus.COMPLETED: [],
        }
        
        if value not in valid_transitions.get(instance.status, []):
            raise serializers.ValidationError(
                f'Cannot transition from {instance.status} to {value}.'
            )
        
        return value
    
    def update(self, instance, validated_data):
        new_status = validated_data.get('status', instance.status)
        
        if new_status == EnrollmentStatus.DROPPED:
            instance.dropped_at = timezone.now()
        elif new_status == EnrollmentStatus.COMPLETED:
            instance.completed_at = timezone.now()
        
        return super().update(instance, validated_data)


class BulkEnrollmentSerializer(serializers.Serializer):
    """
    Serializer for bulk enrollment operations.
    """
    student_ids = serializers.ListField(
        child=serializers.IntegerField(),
        min_length=1,
        help_text='List of student IDs to enroll'
    )
    course_id = serializers.IntegerField(help_text='Course ID to enroll students in')
    
    def validate_course_id(self, value):
        """Validate course exists and is active."""
        try:
            course = Course.objects.get(pk=value)
            if course.status != CourseStatus.ACTIVE:
                raise serializers.ValidationError(
                    'Cannot enroll in an inactive course.'
                )
            return value
        except Course.DoesNotExist:
            raise serializers.ValidationError('Course not found.')
    
    def validate_student_ids(self, value):
        """Validate all students exist and are students."""
        students = User.objects.filter(pk__in=value, role='student')
        if students.count() != len(value):
            raise serializers.ValidationError(
                'One or more student IDs are invalid.'
            )
        return value
