"""
Views for the courses app.
"""

from rest_framework import generics, status, views
from rest_framework.response import Response
from rest_framework.permissions import IsAuthenticated
from rest_framework.decorators import action
from django_filters.rest_framework import DjangoFilterBackend
from rest_framework.filters import SearchFilter, OrderingFilter
from django.db.models import Count, Q
from django.contrib.auth import get_user_model

from .models import Course, Enrollment, EnrollmentStatus
from .serializers import (
    CourseListSerializer,
    CourseDetailSerializer,
    CourseCreateUpdateSerializer,
    EnrollmentListSerializer,
    EnrollmentDetailSerializer,
    EnrollmentCreateSerializer,
    EnrollmentUpdateSerializer,
    BulkEnrollmentSerializer,
)
from .filters import CourseFilter, EnrollmentFilter
from accounts.permissions import (
    IsTeacherOrAdmin,
    IsCourseTeacher,
    ReadOnlyOrTeacherOrAdmin,
)

User = get_user_model()


class CourseListCreateView(generics.ListCreateAPIView):
    """
    API endpoint for listing and creating courses.
    
    GET: List all courses (all authenticated users)
    POST: Create a new course (teachers and admins only)
    """
    permission_classes = [IsAuthenticated, ReadOnlyOrTeacherOrAdmin]
    filter_backends = [DjangoFilterBackend, SearchFilter, OrderingFilter]
    filterset_class = CourseFilter
    search_fields = ['code', 'name', 'description', 'teacher__first_name', 'teacher__last_name']
    ordering_fields = ['code', 'name', 'created_at', 'start_date']
    ordering = ['-created_at']
    
    def get_queryset(self):
        queryset = Course.objects.select_related('teacher').annotate(
            enrolled_count=Count(
                'enrollments',
                filter=Q(enrollments__status=EnrollmentStatus.ACTIVE)
            )
        )
        
        # Filter by user role
        user = self.request.user
        if user.is_teacher:
            # Teachers see their own courses
            queryset = queryset.filter(teacher=user)
        elif user.is_student:
            # Students see active courses they're enrolled in or can enroll
            queryset = queryset.filter(status='active')
        
        return queryset
    
    def get_serializer_class(self):
        if self.request.method == 'POST':
            return CourseCreateUpdateSerializer
        return CourseListSerializer
    
    def create(self, request, *args, **kwargs):
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        course = serializer.save()
        
        return Response({
            'success': True,
            'message': 'Course created successfully.',
            'data': CourseDetailSerializer(course).data
        }, status=status.HTTP_201_CREATED)


class CourseDetailView(generics.RetrieveUpdateDestroyAPIView):
    """
    API endpoint for retrieving, updating, and deleting a course.
    """
    permission_classes = [IsAuthenticated]
    lookup_field = 'pk'
    
    def get_queryset(self):
        return Course.objects.select_related('teacher').prefetch_related(
            'schedules'
        ).annotate(
            enrolled_count=Count(
                'enrollments',
                filter=Q(enrollments__status=EnrollmentStatus.ACTIVE)
            )
        )
    
    def get_serializer_class(self):
        if self.request.method in ['PUT', 'PATCH']:
            return CourseCreateUpdateSerializer
        return CourseDetailSerializer
    
    def get_permissions(self):
        if self.request.method in ['PUT', 'PATCH', 'DELETE']:
            return [IsAuthenticated(), IsCourseTeacher()]
        return [IsAuthenticated()]
    
    def update(self, request, *args, **kwargs):
        partial = kwargs.pop('partial', False)
        instance = self.get_object()
        serializer = self.get_serializer(instance, data=request.data, partial=partial)
        serializer.is_valid(raise_exception=True)
        course = serializer.save()
        
        return Response({
            'success': True,
            'message': 'Course updated successfully.',
            'data': CourseDetailSerializer(course).data
        })
    
    def destroy(self, request, *args, **kwargs):
        instance = self.get_object()
        
        # Check if course has active enrollments
        if instance.enrollments.filter(status=EnrollmentStatus.ACTIVE).exists():
            return Response({
                'success': False,
                'message': 'Cannot delete course with active enrollments. Archive it instead.'
            }, status=status.HTTP_400_BAD_REQUEST)
        
        instance.status = 'archived'
        instance.save()
        
        return Response({
            'success': True,
            'message': 'Course archived successfully.'
        })


class CourseEnrolledStudentsView(generics.ListAPIView):
    """
    API endpoint for listing students enrolled in a specific course.
    """
    serializer_class = EnrollmentListSerializer
    permission_classes = [IsAuthenticated, IsTeacherOrAdmin]
    filter_backends = [SearchFilter, OrderingFilter]
    search_fields = ['student__first_name', 'student__last_name', 'student__student_id']
    ordering_fields = ['enrolled_at', 'student__last_name']
    ordering = ['student__last_name']
    
    def get_queryset(self):
        course_id = self.kwargs.get('course_id')
        return Enrollment.objects.filter(
            course_id=course_id,
            status=EnrollmentStatus.ACTIVE
        ).select_related('student', 'course')


class EnrollmentListCreateView(generics.ListCreateAPIView):
    """
    API endpoint for listing and creating enrollments.
    """
    permission_classes = [IsAuthenticated]
    filter_backends = [DjangoFilterBackend, SearchFilter, OrderingFilter]
    filterset_class = EnrollmentFilter
    search_fields = [
        'student__first_name', 'student__last_name',
        'course__code', 'course__name'
    ]
    ordering_fields = ['enrolled_at', 'status']
    ordering = ['-enrolled_at']
    
    def get_queryset(self):
        user = self.request.user
        queryset = Enrollment.objects.select_related('student', 'course', 'course__teacher')
        
        if user.is_student:
            # Students see only their own enrollments
            queryset = queryset.filter(student=user)
        elif user.is_teacher:
            # Teachers see enrollments for their courses
            queryset = queryset.filter(course__teacher=user)
        
        return queryset
    
    def get_serializer_class(self):
        if self.request.method == 'POST':
            return EnrollmentCreateSerializer
        return EnrollmentListSerializer
    
    def create(self, request, *args, **kwargs):
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        enrollment = serializer.save(status=EnrollmentStatus.PENDING)
        
        return Response({
            'success': True,
            'message': 'Enrollment request submitted successfully.',
            'data': EnrollmentDetailSerializer(enrollment).data
        }, status=status.HTTP_201_CREATED)


class EnrollmentDetailView(generics.RetrieveUpdateDestroyAPIView):
    """
    API endpoint for retrieving, updating, and deleting an enrollment.
    """
    permission_classes = [IsAuthenticated]
    
    def get_queryset(self):
        user = self.request.user
        queryset = Enrollment.objects.select_related('student', 'course', 'course__teacher')
        
        if user.is_student:
            queryset = queryset.filter(student=user)
        elif user.is_teacher:
            queryset = queryset.filter(course__teacher=user)
        
        return queryset
    
    def get_serializer_class(self):
        if self.request.method in ['PUT', 'PATCH']:
            return EnrollmentUpdateSerializer
        return EnrollmentDetailSerializer
    
    def get_permissions(self):
        if self.request.method in ['PUT', 'PATCH', 'DELETE']:
            return [IsAuthenticated(), IsTeacherOrAdmin()]
        return [IsAuthenticated()]
    
    def update(self, request, *args, **kwargs):
        partial = kwargs.pop('partial', False)
        instance = self.get_object()
        serializer = self.get_serializer(instance, data=request.data, partial=partial)
        serializer.is_valid(raise_exception=True)
        enrollment = serializer.save()
        
        return Response({
            'success': True,
            'message': 'Enrollment updated successfully.',
            'data': EnrollmentDetailSerializer(enrollment).data
        })
    
    def destroy(self, request, *args, **kwargs):
        instance = self.get_object()
        instance.drop()
        
        return Response({
            'success': True,
            'message': 'Enrollment dropped successfully.'
        })


class BulkEnrollmentView(views.APIView):
    """
    API endpoint for bulk enrollment operations.
    """
    permission_classes = [IsAuthenticated, IsTeacherOrAdmin]
    
    def post(self, request):
        serializer = BulkEnrollmentSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        
        course_id = serializer.validated_data['course_id']
        student_ids = serializer.validated_data['student_ids']
        
        course = Course.objects.get(pk=course_id)
        students = User.objects.filter(pk__in=student_ids)
        
        created = []
        skipped = []
        
        for student in students:
            enrollment, was_created = Enrollment.objects.get_or_create(
                student=student,
                course=course,
                defaults={'status': EnrollmentStatus.ACTIVE}
            )
            
            if was_created:
                created.append(student.get_full_name())
            else:
                skipped.append(student.get_full_name())
        
        return Response({
            'success': True,
            'message': f'Enrolled {len(created)} students.',
            'data': {
                'enrolled': created,
                'skipped': skipped,
                'total_enrolled': len(created),
                'total_skipped': len(skipped)
            }
        })


class MyCoursesView(generics.ListAPIView):
    """
    API endpoint for listing courses for the current user.
    """
    serializer_class = CourseListSerializer
    permission_classes = [IsAuthenticated]
    
    def get_queryset(self):
        user = self.request.user
        
        if user.is_teacher:
            return Course.objects.filter(teacher=user).annotate(
                enrolled_count=Count(
                    'enrollments',
                    filter=Q(enrollments__status=EnrollmentStatus.ACTIVE)
                )
            )
        elif user.is_student:
            return Course.objects.filter(
                enrollments__student=user,
                enrollments__status=EnrollmentStatus.ACTIVE
            ).annotate(
                enrolled_count=Count(
                    'enrollments',
                    filter=Q(enrollments__status=EnrollmentStatus.ACTIVE)
                )
            )
        
        return Course.objects.none()


class SelfEnrollView(views.APIView):
    """
    API endpoint for students to enroll themselves in a course.
    """
    permission_classes = [IsAuthenticated]
    
    def post(self, request, course_id):
        user = request.user
        
        if not user.is_student:
            return Response({
                'success': False,
                'message': 'Only students can self-enroll.'
            }, status=status.HTTP_403_FORBIDDEN)
        
        try:
            course = Course.objects.get(pk=course_id)
        except Course.DoesNotExist:
            return Response({
                'success': False,
                'message': 'Course not found.'
            }, status=status.HTTP_404_NOT_FOUND)
        
        # Check if course accepts enrollments
        if course.status != 'active':
            return Response({
                'success': False,
                'message': 'This course is not accepting enrollments.'
            }, status=status.HTTP_400_BAD_REQUEST)
        
        # Check if already enrolled
        existing = Enrollment.objects.filter(
            student=user,
            course=course,
            status__in=[EnrollmentStatus.PENDING, EnrollmentStatus.ACTIVE]
        ).first()
        
        if existing:
            return Response({
                'success': False,
                'message': 'You are already enrolled or have a pending enrollment.'
            }, status=status.HTTP_400_BAD_REQUEST)
        
        # Check capacity
        if course.is_full:
            return Response({
                'success': False,
                'message': 'This course is full.'
            }, status=status.HTTP_400_BAD_REQUEST)
        
        # Create enrollment
        enrollment = Enrollment.objects.create(
            student=user,
            course=course,
            status=EnrollmentStatus.PENDING
        )
        
        return Response({
            'success': True,
            'message': 'Enrollment request submitted successfully.',
            'data': EnrollmentDetailSerializer(enrollment).data
        }, status=status.HTTP_201_CREATED)
