"""
Views for the reports app.
"""

from rest_framework import views, status
from rest_framework.response import Response
from rest_framework.permissions import IsAuthenticated
from django.http import HttpResponse
from datetime import date, datetime

from courses.models import Course, Enrollment, EnrollmentStatus
from attendance.models import AttendanceSession
from accounts.permissions import IsTeacherOrAdmin
from .utils import (
    generate_course_attendance_csv,
    generate_student_attendance_csv,
    generate_monthly_report_csv,
    generate_low_attendance_report_csv,
    generate_session_attendance_csv,
    get_monthly_summary,
    get_weekly_summary,
)


class ExportCourseAttendanceView(views.APIView):
    """
    API endpoint to export course attendance as CSV.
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
            
            # Parse date filters
            start_date = request.query_params.get('start_date')
            end_date = request.query_params.get('end_date')
            
            if start_date:
                start_date = datetime.strptime(start_date, '%Y-%m-%d').date()
            if end_date:
                end_date = datetime.strptime(end_date, '%Y-%m-%d').date()
            
            # Generate CSV
            csv_content = generate_course_attendance_csv(course, start_date, end_date)
            
            # Create response
            response = HttpResponse(csv_content.getvalue(), content_type='text/csv')
            filename = f'attendance_{course.code}_{date.today().isoformat()}.csv'
            response['Content-Disposition'] = f'attachment; filename="{filename}"'
            
            return response
            
        except Course.DoesNotExist:
            return Response({
                'success': False,
                'message': 'Course not found.'
            }, status=status.HTTP_404_NOT_FOUND)
        except ValueError as e:
            return Response({
                'success': False,
                'message': f'Invalid date format. Use YYYY-MM-DD. Error: {str(e)}'
            }, status=status.HTTP_400_BAD_REQUEST)


class ExportStudentAttendanceView(views.APIView):
    """
    API endpoint to export student's attendance as CSV.
    """
    permission_classes = [IsAuthenticated]
    
    def get(self, request, student_id=None):
        from django.contrib.auth import get_user_model
        User = get_user_model()
        
        # If no student_id, use current user (for students)
        if student_id is None:
            if request.user.is_student:
                student_id = request.user.id
            else:
                return Response({
                    'success': False,
                    'message': 'Student ID is required.'
                }, status=status.HTTP_400_BAD_REQUEST)
        
        # Permission check
        if request.user.is_student and request.user.id != student_id:
            return Response({
                'success': False,
                'message': 'You can only export your own attendance.'
            }, status=status.HTTP_403_FORBIDDEN)
        
        try:
            student = User.objects.get(pk=student_id, role='student')
        except User.DoesNotExist:
            return Response({
                'success': False,
                'message': 'Student not found.'
            }, status=status.HTTP_404_NOT_FOUND)
        
        # Generate CSV
        csv_content = generate_student_attendance_csv(student)
        
        # Create response
        response = HttpResponse(csv_content.getvalue(), content_type='text/csv')
        filename = f'attendance_{student.student_id or student.id}_{date.today().isoformat()}.csv'
        response['Content-Disposition'] = f'attachment; filename="{filename}"'
        
        return response


class ExportMonthlyReportView(views.APIView):
    """
    API endpoint to export monthly attendance report as CSV.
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
            
            # Get year and month from query params
            year = request.query_params.get('year')
            month = request.query_params.get('month')
            
            if not year or not month:
                # Default to current month
                today = date.today()
                year = int(year) if year else today.year
                month = int(month) if month else today.month
            else:
                year = int(year)
                month = int(month)
            
            # Validate
            if month < 1 or month > 12:
                return Response({
                    'success': False,
                    'message': 'Month must be between 1 and 12.'
                }, status=status.HTTP_400_BAD_REQUEST)
            
            # Generate CSV
            csv_content = generate_monthly_report_csv(course, year, month)
            
            # Create response
            response = HttpResponse(csv_content.getvalue(), content_type='text/csv')
            filename = f'monthly_report_{course.code}_{year}_{month:02d}.csv'
            response['Content-Disposition'] = f'attachment; filename="{filename}"'
            
            return response
            
        except Course.DoesNotExist:
            return Response({
                'success': False,
                'message': 'Course not found.'
            }, status=status.HTTP_404_NOT_FOUND)
        except ValueError as e:
            return Response({
                'success': False,
                'message': f'Invalid year or month. Error: {str(e)}'
            }, status=status.HTTP_400_BAD_REQUEST)


class ExportLowAttendanceReportView(views.APIView):
    """
    API endpoint to export low attendance report as CSV.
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
            
            # Get threshold
            threshold = int(request.query_params.get('threshold', 75))
            
            # Generate CSV
            csv_content = generate_low_attendance_report_csv(course, threshold)
            
            # Create response
            response = HttpResponse(csv_content.getvalue(), content_type='text/csv')
            filename = f'low_attendance_{course.code}_{date.today().isoformat()}.csv'
            response['Content-Disposition'] = f'attachment; filename="{filename}"'
            
            return response
            
        except Course.DoesNotExist:
            return Response({
                'success': False,
                'message': 'Course not found.'
            }, status=status.HTTP_404_NOT_FOUND)


class ExportSessionAttendanceView(views.APIView):
    """
    API endpoint to export attendance for a specific session as CSV.
    """
    permission_classes = [IsAuthenticated, IsTeacherOrAdmin]
    
    def get(self, request, session_id):
        try:
            session = AttendanceSession.objects.select_related('course').get(pk=session_id)
            
            # Check permission
            if not request.user.is_admin and session.course.teacher != request.user:
                return Response({
                    'success': False,
                    'message': 'Access denied.'
                }, status=status.HTTP_403_FORBIDDEN)
            
            # Generate CSV
            csv_content = generate_session_attendance_csv(session)
            
            # Create response
            response = HttpResponse(csv_content.getvalue(), content_type='text/csv')
            filename = f'session_{session.course.code}_{session.date.isoformat()}.csv'
            response['Content-Disposition'] = f'attachment; filename="{filename}"'
            
            return response
            
        except AttendanceSession.DoesNotExist:
            return Response({
                'success': False,
                'message': 'Session not found.'
            }, status=status.HTTP_404_NOT_FOUND)


class MonthlyReportView(views.APIView):
    """
    API endpoint for monthly attendance report (JSON).
    """
    permission_classes = [IsAuthenticated]
    
    def get(self, request, course_id):
        try:
            course = Course.objects.get(pk=course_id)
            
            # Permission check for students
            if request.user.is_student:
                is_enrolled = Enrollment.objects.filter(
                    student=request.user,
                    course=course,
                    status=EnrollmentStatus.ACTIVE
                ).exists()
                if not is_enrolled:
                    return Response({
                        'success': False,
                        'message': 'Access denied.'
                    }, status=status.HTTP_403_FORBIDDEN)
            
            # Get year and month
            today = date.today()
            year = int(request.query_params.get('year', today.year))
            month = int(request.query_params.get('month', today.month))
            
            if month < 1 or month > 12:
                return Response({
                    'success': False,
                    'message': 'Month must be between 1 and 12.'
                }, status=status.HTTP_400_BAD_REQUEST)
            
            summary = get_monthly_summary(course, year, month)
            
            return Response({
                'success': True,
                'data': {
                    'course_code': course.code,
                    'course_name': course.name,
                    **summary
                }
            })
            
        except Course.DoesNotExist:
            return Response({
                'success': False,
                'message': 'Course not found.'
            }, status=status.HTTP_404_NOT_FOUND)


class WeeklyReportView(views.APIView):
    """
    API endpoint for weekly attendance report (JSON).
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
            
            # Get start date (defaults to start of current week)
            start_date_str = request.query_params.get('start_date')
            if start_date_str:
                start_date = datetime.strptime(start_date_str, '%Y-%m-%d').date()
            else:
                today = date.today()
                start_date = today - timedelta(days=today.weekday())
            
            summary = get_weekly_summary(course, start_date)
            
            return Response({
                'success': True,
                'data': {
                    'course_code': course.code,
                    'course_name': course.name,
                    **summary
                }
            })
            
        except Course.DoesNotExist:
            return Response({
                'success': False,
                'message': 'Course not found.'
            }, status=status.HTTP_404_NOT_FOUND)
        except ValueError as e:
            return Response({
                'success': False,
                'message': f'Invalid date format. Use YYYY-MM-DD. Error: {str(e)}'
            }, status=status.HTTP_400_BAD_REQUEST)


class DashboardStatsView(views.APIView):
    """
    API endpoint for dashboard statistics.
    """
    permission_classes = [IsAuthenticated]
    
    def get(self, request):
        user = request.user
        
        from django.contrib.auth import get_user_model
        User = get_user_model()
        
        if user.is_admin:
            # Admin dashboard
            total_students = User.objects.filter(role='student', is_active=True).count()
            total_teachers = User.objects.filter(role='teacher', is_active=True).count()
            total_courses = Course.objects.filter(status='active').count()
            total_sessions = AttendanceSession.objects.count()
            
            return Response({
                'success': True,
                'data': {
                    'total_students': total_students,
                    'total_teachers': total_teachers,
                    'total_courses': total_courses,
                    'total_sessions': total_sessions,
                }
            })
        
        elif user.is_teacher:
            # Teacher dashboard
            courses = Course.objects.filter(teacher=user, status='active')
            total_students = Enrollment.objects.filter(
                course__in=courses,
                status=EnrollmentStatus.ACTIVE
            ).values('student').distinct().count()
            
            today = date.today()
            sessions_today = AttendanceSession.objects.filter(
                course__in=courses,
                date=today
            ).count()
            
            return Response({
                'success': True,
                'data': {
                    'total_courses': courses.count(),
                    'total_students': total_students,
                    'sessions_today': sessions_today,
                }
            })
        
        elif user.is_student:
            # Student dashboard
            enrollments = Enrollment.objects.filter(
                student=user,
                status=EnrollmentStatus.ACTIVE
            )
            
            from attendance.models import AttendanceRecord, AttendanceStatus
            from attendance.utils import calculate_student_attendance_percentage
            
            total_courses = enrollments.count()
            
            # Calculate overall attendance
            total_records = 0
            attended_records = 0
            
            for enrollment in enrollments:
                records = AttendanceRecord.objects.filter(
                    student=user,
                    session__course=enrollment.course
                )
                total_records += records.count()
                attended_records += records.filter(
                    status__in=[AttendanceStatus.PRESENT, AttendanceStatus.LATE, AttendanceStatus.EXCUSED]
                ).count()
            
            overall_percentage = (attended_records / total_records * 100) if total_records > 0 else 0
            
            return Response({
                'success': True,
                'data': {
                    'total_courses': total_courses,
                    'total_sessions': total_records,
                    'attended_sessions': attended_records,
                    'overall_attendance_percentage': round(overall_percentage, 2),
                }
            })
        
        return Response({
            'success': False,
            'message': 'Unknown user role.'
        }, status=status.HTTP_400_BAD_REQUEST)
