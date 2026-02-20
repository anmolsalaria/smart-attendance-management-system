"""
Serializers for the attendance app.
"""

from rest_framework import serializers
from django.contrib.auth import get_user_model
from django.utils import timezone
from django.db import transaction

from .models import AttendanceSession, AttendanceRecord, AttendanceSummary, AttendanceStatus
from courses.models import Course, Enrollment, EnrollmentStatus

User = get_user_model()


class AttendanceRecordSerializer(serializers.ModelSerializer):
    """
    Serializer for attendance records.
    """
    student_name = serializers.CharField(source='student.get_full_name', read_only=True)
    student_id = serializers.CharField(source='student.student_id', read_only=True)
    status_display = serializers.CharField(source='get_status_display', read_only=True)
    
    class Meta:
        model = AttendanceRecord
        fields = [
            'id', 'student', 'student_name', 'student_id',
            'status', 'status_display', 'marked_at',
            'remarks', 'minutes_late'
        ]
        read_only_fields = ['marked_at']


class AttendanceRecordCreateSerializer(serializers.ModelSerializer):
    """
    Serializer for creating attendance records.
    """
    
    class Meta:
        model = AttendanceRecord
        fields = ['student', 'status', 'remarks', 'minutes_late']
    
    def validate_student(self, value):
        """Ensure student is enrolled in the course."""
        session = self.context.get('session')
        if session:
            is_enrolled = Enrollment.objects.filter(
                student=value,
                course=session.course,
                status=EnrollmentStatus.ACTIVE
            ).exists()
            
            if not is_enrolled:
                raise serializers.ValidationError(
                    'Student is not enrolled in this course.'
                )
        return value


class AttendanceSessionListSerializer(serializers.ModelSerializer):
    """
    Lightweight serializer for listing attendance sessions.
    """
    course_code = serializers.CharField(source='course.code', read_only=True)
    course_name = serializers.CharField(source='course.name', read_only=True)
    present_count = serializers.IntegerField(read_only=True)
    absent_count = serializers.IntegerField(read_only=True)
    
    class Meta:
        model = AttendanceSession
        fields = [
            'id', 'course', 'course_code', 'course_name',
            'date', 'start_time', 'end_time', 'topic',
            'is_open', 'present_count', 'absent_count'
        ]


class AttendanceSessionDetailSerializer(serializers.ModelSerializer):
    """
    Detailed serializer for attendance session.
    """
    course_code = serializers.CharField(source='course.code', read_only=True)
    course_name = serializers.CharField(source='course.name', read_only=True)
    created_by_name = serializers.CharField(source='created_by.get_full_name', read_only=True)
    records = AttendanceRecordSerializer(many=True, read_only=True)
    attendance_count = serializers.IntegerField(read_only=True)
    present_count = serializers.IntegerField(read_only=True)
    absent_count = serializers.IntegerField(read_only=True)
    
    class Meta:
        model = AttendanceSession
        fields = [
            'id', 'course', 'course_code', 'course_name',
            'date', 'start_time', 'end_time', 'topic', 'notes',
            'is_open', 'created_by', 'created_by_name',
            'attendance_count', 'present_count', 'absent_count',
            'records', 'created_at', 'updated_at'
        ]
        read_only_fields = ['created_by', 'created_at', 'updated_at']


class AttendanceSessionCreateSerializer(serializers.ModelSerializer):
    """
    Serializer for creating attendance sessions.
    """
    
    class Meta:
        model = AttendanceSession
        fields = ['course', 'date', 'start_time', 'end_time', 'topic', 'notes']
    
    def validate_course(self, value):
        """Ensure the user is the teacher of the course."""
        user = self.context['request'].user
        if not user.is_admin and value.teacher != user:
            raise serializers.ValidationError(
                'You can only create sessions for your own courses.'
            )
        return value
    
    def validate(self, attrs):
        """Validate session doesn't already exist."""
        course = attrs.get('course')
        date = attrs.get('date')
        start_time = attrs.get('start_time')
        
        if AttendanceSession.objects.filter(
            course=course,
            date=date,
            start_time=start_time
        ).exists():
            raise serializers.ValidationError(
                'An attendance session already exists for this course at this time.'
            )
        
        return attrs
    
    def create(self, validated_data):
        validated_data['created_by'] = self.context['request'].user
        return super().create(validated_data)


class BulkAttendanceSerializer(serializers.Serializer):
    """
    Serializer for marking attendance for multiple students.
    """
    session_id = serializers.IntegerField()
    attendance = serializers.ListField(
        child=serializers.DictField(
            child=serializers.CharField()
        )
    )
    
    def validate_session_id(self, value):
        """Validate session exists and is open."""
        try:
            session = AttendanceSession.objects.get(pk=value)
            if not session.is_open:
                raise serializers.ValidationError(
                    'This attendance session is closed.'
                )
            return value
        except AttendanceSession.DoesNotExist:
            raise serializers.ValidationError('Session not found.')
    
    def validate_attendance(self, value):
        """Validate attendance data structure."""
        for item in value:
            if 'student_id' not in item:
                raise serializers.ValidationError(
                    'Each attendance item must have a student_id.'
                )
            if 'status' not in item:
                raise serializers.ValidationError(
                    'Each attendance item must have a status.'
                )
            if item['status'] not in dict(AttendanceStatus.choices):
                raise serializers.ValidationError(
                    f"Invalid status: {item['status']}"
                )
        return value
    
    @transaction.atomic
    def create(self, validated_data):
        session = AttendanceSession.objects.get(pk=validated_data['session_id'])
        user = self.context['request'].user
        
        created = []
        updated = []
        errors = []
        
        for item in validated_data['attendance']:
            try:
                student = User.objects.get(pk=item['student_id'])
                
                record, was_created = AttendanceRecord.objects.update_or_create(
                    session=session,
                    student=student,
                    defaults={
                        'status': item['status'],
                        'marked_by': user,
                        'remarks': item.get('remarks', ''),
                        'minutes_late': int(item.get('minutes_late', 0)),
                    }
                )
                
                if was_created:
                    created.append(student.get_full_name())
                else:
                    updated.append(student.get_full_name())
                    
            except User.DoesNotExist:
                errors.append(f"Student ID {item['student_id']} not found")
            except Exception as e:
                errors.append(str(e))
        
        return {
            'session': session,
            'created': created,
            'updated': updated,
            'errors': errors
        }


class AttendanceSummarySerializer(serializers.ModelSerializer):
    """
    Serializer for attendance summaries.
    """
    student_name = serializers.CharField(source='student.get_full_name', read_only=True)
    student_id = serializers.CharField(source='student.student_id', read_only=True)
    course_code = serializers.CharField(source='course.code', read_only=True)
    course_name = serializers.CharField(source='course.name', read_only=True)
    
    class Meta:
        model = AttendanceSummary
        fields = [
            'id', 'student', 'student_name', 'student_id',
            'course', 'course_code', 'course_name',
            'total_sessions', 'present_count', 'absent_count',
            'late_count', 'excused_count', 'attendance_percentage',
            'last_updated'
        ]


class StudentAttendanceDetailSerializer(serializers.Serializer):
    """
    Serializer for detailed student attendance for a course.
    """
    course_code = serializers.CharField()
    course_name = serializers.CharField()
    teacher_name = serializers.CharField()
    total_sessions = serializers.IntegerField()
    present_count = serializers.IntegerField()
    absent_count = serializers.IntegerField()
    late_count = serializers.IntegerField()
    excused_count = serializers.IntegerField()
    attendance_percentage = serializers.DecimalField(max_digits=5, decimal_places=2)
    records = AttendanceRecordSerializer(many=True)


class QuickAttendanceSerializer(serializers.Serializer):
    """
    Serializer for quick attendance marking.
    """
    course_id = serializers.IntegerField()
    date = serializers.DateField(default=timezone.now().date())
    present_student_ids = serializers.ListField(
        child=serializers.IntegerField(),
        required=False,
        default=list
    )
    late_student_ids = serializers.ListField(
        child=serializers.IntegerField(),
        required=False,
        default=list
    )
    excused_student_ids = serializers.ListField(
        child=serializers.IntegerField(),
        required=False,
        default=list
    )
    
    def validate_course_id(self, value):
        """Validate course exists."""
        try:
            Course.objects.get(pk=value)
            return value
        except Course.DoesNotExist:
            raise serializers.ValidationError('Course not found.')
