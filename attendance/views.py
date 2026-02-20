"""
Views for the attendance app.
"""

from rest_framework import generics, status, views
from rest_framework.response import Response
from rest_framework.permissions import IsAuthenticated
from django_filters.rest_framework import DjangoFilterBackend
from rest_framework.filters import SearchFilter, OrderingFilter
from django.db.models import Count, Q
from django.db import transaction
from django.utils import timezone

from .models import AttendanceSession, AttendanceRecord, AttendanceSummary, AttendanceStatus
from .serializers import (
    AttendanceSessionListSerializer,
    AttendanceSessionDetailSerializer,
    AttendanceSessionCreateSerializer,
    AttendanceRecordSerializer,
    AttendanceRecordCreateSerializer,
    BulkAttendanceSerializer,
    AttendanceSummarySerializer,
    QuickAttendanceSerializer,
)
from .filters import AttendanceSessionFilter, AttendanceRecordFilter
from .utils import (
    calculate_student_attendance_percentage,
    calculate_course_attendance_stats,
    calculate_session_attendance_stats,
    get_students_below_threshold,
    update_attendance_summary,
    batch_update_summaries,
    get_attendance_trends,
)
from courses.models import Course, Enrollment, EnrollmentStatus
from accounts.permissions import IsTeacherOrAdmin, IsCourseTeacher


class AttendanceSessionListCreateView(generics.ListCreateAPIView):
    """
    API endpoint for listing and creating attendance sessions.
    """
    permission_classes = [IsAuthenticated]
    filter_backends = [DjangoFilterBackend, SearchFilter, OrderingFilter]
    filterset_class = AttendanceSessionFilter
    search_fields = ['topic', 'course__code', 'course__name']
    ordering_fields = ['date', 'start_time', 'created_at']
    ordering = ['-date', '-start_time']
    
    def get_queryset(self):
        user = self.request.user
        queryset = AttendanceSession.objects.select_related('course', 'created_by')
        
        if user.is_teacher:
            queryset = queryset.filter(course__teacher=user)
        elif user.is_student:
            # Students see sessions for courses they're enrolled in
            enrolled_courses = Enrollment.objects.filter(
                student=user,
                status=EnrollmentStatus.ACTIVE
            ).values_list('course_id', flat=True)
            queryset = queryset.filter(course_id__in=enrolled_courses)
        
        return queryset
    
    def get_serializer_class(self):
        if self.request.method == 'POST':
            return AttendanceSessionCreateSerializer
        return AttendanceSessionListSerializer
    
    def get_permissions(self):
        if self.request.method == 'POST':
            return [IsAuthenticated(), IsTeacherOrAdmin()]
        return [IsAuthenticated()]
    
    def create(self, request, *args, **kwargs):
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        session = serializer.save()
        
        return Response({
            'success': True,
            'message': 'Attendance session created successfully.',
            'data': AttendanceSessionDetailSerializer(session).data
        }, status=status.HTTP_201_CREATED)


class AttendanceSessionDetailView(generics.RetrieveUpdateDestroyAPIView):
    """
    API endpoint for retrieving, updating, and deleting an attendance session.
    """
    permission_classes = [IsAuthenticated]
    
    def get_queryset(self):
        return AttendanceSession.objects.select_related(
            'course', 'created_by'
        ).prefetch_related('records__student')
    
    def get_serializer_class(self):
        if self.request.method in ['PUT', 'PATCH']:
            return AttendanceSessionCreateSerializer
        return AttendanceSessionDetailSerializer
    
    def get_permissions(self):
        if self.request.method in ['PUT', 'PATCH', 'DELETE']:
            return [IsAuthenticated(), IsTeacherOrAdmin()]
        return [IsAuthenticated()]
    
    def update(self, request, *args, **kwargs):
        partial = kwargs.pop('partial', False)
        instance = self.get_object()
        serializer = self.get_serializer(instance, data=request.data, partial=partial)
        serializer.is_valid(raise_exception=True)
        session = serializer.save()
        
        return Response({
            'success': True,
            'message': 'Attendance session updated successfully.',
            'data': AttendanceSessionDetailSerializer(session).data
        })
    
    def destroy(self, request, *args, **kwargs):
        instance = self.get_object()
        instance.delete()
        
        return Response({
            'success': True,
            'message': 'Attendance session deleted successfully.'
        })


class CloseSessionView(views.APIView):
    """
    API endpoint for closing an attendance session.
    """
    permission_classes = [IsAuthenticated, IsTeacherOrAdmin]
    
    def post(self, request, pk):
        try:
            session = AttendanceSession.objects.get(pk=pk)
            
            # Check permission
            if not request.user.is_admin and session.course.teacher != request.user:
                return Response({
                    'success': False,
                    'message': 'You can only close sessions for your own courses.'
                }, status=status.HTTP_403_FORBIDDEN)
            
            session.close_session()
            
            # Update attendance summaries
            batch_update_summaries(session.course)
            
            return Response({
                'success': True,
                'message': 'Session closed successfully.',
                'data': AttendanceSessionDetailSerializer(session).data
            })
            
        except AttendanceSession.DoesNotExist:
            return Response({
                'success': False,
                'message': 'Session not found.'
            }, status=status.HTTP_404_NOT_FOUND)


class AttendanceRecordListView(generics.ListAPIView):
    """
    API endpoint for listing attendance records.
    """
    serializer_class = AttendanceRecordSerializer
    permission_classes = [IsAuthenticated]
    filter_backends = [DjangoFilterBackend, SearchFilter, OrderingFilter]
    filterset_class = AttendanceRecordFilter
    search_fields = ['student__first_name', 'student__last_name', 'student__student_id']
    ordering_fields = ['session__date', 'status', 'student__last_name']
    ordering = ['-session__date']
    
    def get_queryset(self):
        user = self.request.user
        queryset = AttendanceRecord.objects.select_related(
            'session', 'session__course', 'student', 'marked_by'
        )
        
        if user.is_student:
            queryset = queryset.filter(student=user)
        elif user.is_teacher:
            queryset = queryset.filter(session__course__teacher=user)
        
        return queryset


class MarkAttendanceView(views.APIView):
    """
    API endpoint for marking attendance for a single student.
    """
    permission_classes = [IsAuthenticated, IsTeacherOrAdmin]
    
    def post(self, request, session_id):
        try:
            session = AttendanceSession.objects.get(pk=session_id)
            
            if not session.is_open:
                return Response({
                    'success': False,
                    'message': 'This session is closed for attendance marking.'
                }, status=status.HTTP_400_BAD_REQUEST)
            
            serializer = AttendanceRecordCreateSerializer(
                data=request.data,
                context={'session': session, 'request': request}
            )
            serializer.is_valid(raise_exception=True)
            
            record, created = AttendanceRecord.objects.update_or_create(
                session=session,
                student=serializer.validated_data['student'],
                defaults={
                    'status': serializer.validated_data['status'],
                    'marked_by': request.user,
                    'remarks': serializer.validated_data.get('remarks', ''),
                    'minutes_late': serializer.validated_data.get('minutes_late', 0),
                }
            )
            
            return Response({
                'success': True,
                'message': 'Attendance marked successfully.',
                'data': AttendanceRecordSerializer(record).data
            }, status=status.HTTP_201_CREATED if created else status.HTTP_200_OK)
            
        except AttendanceSession.DoesNotExist:
            return Response({
                'success': False,
                'message': 'Session not found.'
            }, status=status.HTTP_404_NOT_FOUND)


class BulkMarkAttendanceView(views.APIView):
    """
    API endpoint for marking attendance for multiple students at once.
    """
    permission_classes = [IsAuthenticated, IsTeacherOrAdmin]
    
    def post(self, request):
        serializer = BulkAttendanceSerializer(
            data=request.data,
            context={'request': request}
        )
        serializer.is_valid(raise_exception=True)
        result = serializer.save()
        
        return Response({
            'success': True,
            'message': f"Marked attendance for {len(result['created']) + len(result['updated'])} students.",
            'data': {
                'created': result['created'],
                'updated': result['updated'],
                'errors': result['errors'],
                'total_created': len(result['created']),
                'total_updated': len(result['updated']),
            }
        })


class QuickAttendanceView(views.APIView):
    """
    API endpoint for quick attendance marking (creates session and marks attendance).
    """
    permission_classes = [IsAuthenticated, IsTeacherOrAdmin]
    
    @transaction.atomic
    def post(self, request):
        serializer = QuickAttendanceSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        
        data = serializer.validated_data
        course = Course.objects.get(pk=data['course_id'])
        
        # Check permission
        if not request.user.is_admin and course.teacher != request.user:
            return Response({
                'success': False,
                'message': 'You can only mark attendance for your own courses.'
            }, status=status.HTTP_403_FORBIDDEN)
        
        # Create or get session
        session, created = AttendanceSession.objects.get_or_create(
            course=course,
            date=data['date'],
            defaults={
                'created_by': request.user,
                'start_time': timezone.now().time(),
            }
        )
        
        # Get all enrolled students
        enrollments = Enrollment.objects.filter(
            course=course,
            status=EnrollmentStatus.ACTIVE
        ).select_related('student')
        
        present_ids = set(data.get('present_student_ids', []))
        late_ids = set(data.get('late_student_ids', []))
        excused_ids = set(data.get('excused_student_ids', []))
        
        marked_count = 0
        
        for enrollment in enrollments:
            student = enrollment.student
            
            if student.id in present_ids:
                attendance_status = AttendanceStatus.PRESENT
            elif student.id in late_ids:
                attendance_status = AttendanceStatus.LATE
            elif student.id in excused_ids:
                attendance_status = AttendanceStatus.EXCUSED
            else:
                attendance_status = AttendanceStatus.ABSENT
            
            AttendanceRecord.objects.update_or_create(
                session=session,
                student=student,
                defaults={
                    'status': attendance_status,
                    'marked_by': request.user,
                }
            )
            marked_count += 1
        
        return Response({
            'success': True,
            'message': f'Attendance marked for {marked_count} students.',
            'data': {
                'session_id': session.id,
                'session_created': created,
                'students_marked': marked_count,
            }
        })


class StudentAttendanceView(generics.ListAPIView):
    """
    API endpoint for viewing a student's attendance records.
    """
    serializer_class = AttendanceRecordSerializer
    permission_classes = [IsAuthenticated]
    filter_backends = [DjangoFilterBackend, OrderingFilter]
    filterset_class = AttendanceRecordFilter
    ordering = ['-session__date']
    
    def get_queryset(self):
        student_id = self.kwargs.get('student_id')
        user = self.request.user
        
        # Students can only view their own attendance
        if user.is_student and user.id != student_id:
            return AttendanceRecord.objects.none()
        
        return AttendanceRecord.objects.filter(
            student_id=student_id
        ).select_related('session', 'session__course')


class CourseAttendanceStatsView(views.APIView):
    """
    API endpoint for course attendance statistics.
    """
    permission_classes = [IsAuthenticated]
    
    def get(self, request, course_id):
        try:
            course = Course.objects.get(pk=course_id)
            
            # Check access
            user = request.user
            if user.is_student:
                is_enrolled = Enrollment.objects.filter(
                    student=user,
                    course=course,
                    status=EnrollmentStatus.ACTIVE
                ).exists()
                if not is_enrolled:
                    return Response({
                        'success': False,
                        'message': 'You are not enrolled in this course.'
                    }, status=status.HTTP_403_FORBIDDEN)
            
            stats = calculate_course_attendance_stats(course)
            
            return Response({
                'success': True,
                'data': {
                    'course_code': course.code,
                    'course_name': course.name,
                    **stats
                }
            })
            
        except Course.DoesNotExist:
            return Response({
                'success': False,
                'message': 'Course not found.'
            }, status=status.HTTP_404_NOT_FOUND)


class StudentCourseAttendanceView(views.APIView):
    """
    API endpoint for getting a student's attendance in a specific course.
    """
    permission_classes = [IsAuthenticated]
    
    def get(self, request, course_id, student_id=None):
        user = request.user
        
        # If no student_id provided and user is student, use their own ID
        if student_id is None and user.is_student:
            student_id = user.id
        
        # Permission check
        if user.is_student and user.id != student_id:
            return Response({
                'success': False,
                'message': 'You can only view your own attendance.'
            }, status=status.HTTP_403_FORBIDDEN)
        
        try:
            course = Course.objects.get(pk=course_id)
        except Course.DoesNotExist:
            return Response({
                'success': False,
                'message': 'Course not found.'
            }, status=status.HTTP_404_NOT_FOUND)
        
        from django.contrib.auth import get_user_model
        User = get_user_model()
        
        try:
            student = User.objects.get(pk=student_id)
        except User.DoesNotExist:
            return Response({
                'success': False,
                'message': 'Student not found.'
            }, status=status.HTTP_404_NOT_FOUND)
        
        # Get records
        records = AttendanceRecord.objects.filter(
            student=student,
            session__course=course
        ).select_related('session').order_by('-session__date')
        
        percentage = calculate_student_attendance_percentage(student, course)
        
        # Count by status
        present_count = records.filter(status=AttendanceStatus.PRESENT).count()
        absent_count = records.filter(status=AttendanceStatus.ABSENT).count()
        late_count = records.filter(status=AttendanceStatus.LATE).count()
        excused_count = records.filter(status=AttendanceStatus.EXCUSED).count()
        
        return Response({
            'success': True,
            'data': {
                'student_id': student.id,
                'student_name': student.get_full_name(),
                'course_code': course.code,
                'course_name': course.name,
                'total_sessions': records.count(),
                'present_count': present_count,
                'absent_count': absent_count,
                'late_count': late_count,
                'excused_count': excused_count,
                'attendance_percentage': float(percentage),
                'records': AttendanceRecordSerializer(records, many=True).data
            }
        })


class AttendanceSummaryListView(generics.ListAPIView):
    """
    API endpoint for listing attendance summaries.
    """
    serializer_class = AttendanceSummarySerializer
    permission_classes = [IsAuthenticated]
    filter_backends = [DjangoFilterBackend, OrderingFilter]
    ordering_fields = ['attendance_percentage', 'total_sessions']
    ordering = ['-attendance_percentage']
    
    def get_queryset(self):
        user = self.request.user
        queryset = AttendanceSummary.objects.select_related('student', 'course')
        
        if user.is_student:
            queryset = queryset.filter(student=user)
        elif user.is_teacher:
            queryset = queryset.filter(course__teacher=user)
        
        course_id = self.request.query_params.get('course')
        if course_id:
            queryset = queryset.filter(course_id=course_id)
        
        return queryset


class LowAttendanceView(views.APIView):
    """
    API endpoint for getting students with low attendance.
    """
    permission_classes = [IsAuthenticated, IsTeacherOrAdmin]
    
    def get(self, request, course_id):
        try:
            course = Course.objects.get(pk=course_id)
            
            # Check permission
            if not request.user.is_admin and course.teacher != request.user:
                return Response({
                    'success': False,
                    'message': 'Access denied.'
                }, status=status.HTTP_403_FORBIDDEN)
            
            threshold = int(request.query_params.get('threshold', 75))
            students = get_students_below_threshold(course, threshold)
            
            return Response({
                'success': True,
                'data': {
                    'course_code': course.code,
                    'course_name': course.name,
                    'threshold': threshold,
                    'count': len(students),
                    'students': students
                }
            })
            
        except Course.DoesNotExist:
            return Response({
                'success': False,
                'message': 'Course not found.'
            }, status=status.HTTP_404_NOT_FOUND)


class AttendanceTrendsView(views.APIView):
    """
    API endpoint for attendance trends.
    """
    permission_classes = [IsAuthenticated, IsTeacherOrAdmin]
    
    def get(self, request, course_id):
        try:
            course = Course.objects.get(pk=course_id)
            
            days = int(request.query_params.get('days', 30))
            trends = get_attendance_trends(course, days)
            
            return Response({
                'success': True,
                'data': {
                    'course_code': course.code,
                    'course_name': course.name,
                    'days': days,
                    'trends': trends
                }
            })
            
        except Course.DoesNotExist:
            return Response({
                'success': False,
                'message': 'Course not found.'
            }, status=status.HTTP_404_NOT_FOUND)


class MyAttendanceView(views.APIView):
    """
    API endpoint for current user's attendance summary.
    """
    permission_classes = [IsAuthenticated]
    
    def get(self, request):
        user = request.user
        
        if not user.is_student:
            return Response({
                'success': False,
                'message': 'This endpoint is only for students.'
            }, status=status.HTTP_403_FORBIDDEN)
        
        enrollments = Enrollment.objects.filter(
            student=user,
            status=EnrollmentStatus.ACTIVE
        ).select_related('course')
        
        summaries = []
        for enrollment in enrollments:
            percentage = calculate_student_attendance_percentage(user, enrollment.course)
            
            records = AttendanceRecord.objects.filter(
                student=user,
                session__course=enrollment.course
            )
            
            summaries.append({
                'course_id': enrollment.course.id,
                'course_code': enrollment.course.code,
                'course_name': enrollment.course.name,
                'total_sessions': records.count(),
                'present_count': records.filter(status=AttendanceStatus.PRESENT).count(),
                'absent_count': records.filter(status=AttendanceStatus.ABSENT).count(),
                'late_count': records.filter(status=AttendanceStatus.LATE).count(),
                'excused_count': records.filter(status=AttendanceStatus.EXCUSED).count(),
                'attendance_percentage': float(percentage),
            })
        
        return Response({
            'success': True,
            'data': {
                'student_name': user.get_full_name(),
                'student_id': user.student_id,
                'courses': summaries
            }
        })
