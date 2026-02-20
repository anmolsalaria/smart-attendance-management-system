"""
Utility functions for attendance calculations.
"""

from django.db.models import Count, Q
from django.utils import timezone
from datetime import date
from decimal import Decimal

from .models import AttendanceRecord, AttendanceSession, AttendanceSummary, AttendanceStatus
from courses.models import Enrollment, EnrollmentStatus


def calculate_student_attendance_percentage(student, course):
    """
    Calculate attendance percentage for a student in a course.
    
    Args:
        student: User object (student)
        course: Course object
        
    Returns:
        Decimal: Attendance percentage (0-100)
    """
    total_sessions = AttendanceSession.objects.filter(course=course).count()
    
    if total_sessions == 0:
        return Decimal('0.00')
    
    attended = AttendanceRecord.objects.filter(
        student=student,
        session__course=course,
        status__in=[AttendanceStatus.PRESENT, AttendanceStatus.LATE, AttendanceStatus.EXCUSED]
    ).count()
    
    percentage = (Decimal(attended) / Decimal(total_sessions)) * 100
    return round(percentage, 2)


def calculate_course_attendance_stats(course):
    """
    Calculate attendance statistics for a course.
    
    Args:
        course: Course object
        
    Returns:
        dict: Attendance statistics
    """
    sessions = AttendanceSession.objects.filter(course=course)
    total_sessions = sessions.count()
    
    enrolled_count = Enrollment.objects.filter(
        course=course,
        status=EnrollmentStatus.ACTIVE
    ).count()
    
    total_possible = total_sessions * enrolled_count
    
    records = AttendanceRecord.objects.filter(session__course=course)
    
    present_count = records.filter(status=AttendanceStatus.PRESENT).count()
    absent_count = records.filter(status=AttendanceStatus.ABSENT).count()
    late_count = records.filter(status=AttendanceStatus.LATE).count()
    excused_count = records.filter(status=AttendanceStatus.EXCUSED).count()
    
    attended_count = present_count + late_count + excused_count
    
    average_percentage = (
        (Decimal(attended_count) / Decimal(total_possible)) * 100
        if total_possible > 0 else Decimal('0.00')
    )
    
    return {
        'total_sessions': total_sessions,
        'enrolled_students': enrolled_count,
        'total_records': records.count(),
        'present_count': present_count,
        'absent_count': absent_count,
        'late_count': late_count,
        'excused_count': excused_count,
        'average_percentage': round(average_percentage, 2),
    }


def calculate_session_attendance_stats(session):
    """
    Calculate attendance statistics for a specific session.
    
    Args:
        session: AttendanceSession object
        
    Returns:
        dict: Session attendance statistics
    """
    enrolled_count = Enrollment.objects.filter(
        course=session.course,
        status=EnrollmentStatus.ACTIVE
    ).count()
    
    records = session.records.all()
    
    present_count = records.filter(status=AttendanceStatus.PRESENT).count()
    absent_count = records.filter(status=AttendanceStatus.ABSENT).count()
    late_count = records.filter(status=AttendanceStatus.LATE).count()
    excused_count = records.filter(status=AttendanceStatus.EXCUSED).count()
    
    not_marked = enrolled_count - records.count()
    
    attendance_rate = (
        (Decimal(present_count + late_count + excused_count) / Decimal(enrolled_count)) * 100
        if enrolled_count > 0 else Decimal('0.00')
    )
    
    return {
        'enrolled_students': enrolled_count,
        'present_count': present_count,
        'absent_count': absent_count,
        'late_count': late_count,
        'excused_count': excused_count,
        'not_marked': not_marked,
        'attendance_rate': round(attendance_rate, 2),
    }


def get_students_below_threshold(course, threshold=75):
    """
    Get students with attendance below a threshold.
    
    Args:
        course: Course object
        threshold: Minimum attendance percentage
        
    Returns:
        list: List of students below threshold with their percentages
    """
    enrollments = Enrollment.objects.filter(
        course=course,
        status=EnrollmentStatus.ACTIVE
    ).select_related('student')
    
    below_threshold = []
    
    for enrollment in enrollments:
        percentage = calculate_student_attendance_percentage(
            enrollment.student, course
        )
        if percentage < threshold:
            below_threshold.append({
                'student': enrollment.student,
                'student_name': enrollment.student.get_full_name(),
                'student_id': enrollment.student.student_id,
                'attendance_percentage': percentage,
            })
    
    return sorted(below_threshold, key=lambda x: x['attendance_percentage'])


def get_monthly_attendance_data(course, year, month):
    """
    Get attendance data for a specific month.
    
    Args:
        course: Course object
        year: Year (integer)
        month: Month (1-12)
        
    Returns:
        dict: Monthly attendance data
    """
    sessions = AttendanceSession.objects.filter(
        course=course,
        date__year=year,
        date__month=month
    ).order_by('date')
    
    enrollments = Enrollment.objects.filter(
        course=course,
        status=EnrollmentStatus.ACTIVE
    ).select_related('student')
    
    student_data = []
    
    for enrollment in enrollments:
        student = enrollment.student
        records = AttendanceRecord.objects.filter(
            student=student,
            session__in=sessions
        ).select_related('session')
        
        daily_attendance = {}
        for record in records:
            daily_attendance[record.session.date.day] = record.status
        
        present = sum(1 for s in daily_attendance.values() if s in ['present', 'late', 'excused'])
        total = sessions.count()
        
        student_data.append({
            'student_id': student.id,
            'student_name': student.get_full_name(),
            'student_number': student.student_id,
            'daily_attendance': daily_attendance,
            'present_count': present,
            'total_sessions': total,
            'percentage': round((present / total) * 100, 2) if total > 0 else 0,
        })
    
    return {
        'course_code': course.code,
        'course_name': course.name,
        'year': year,
        'month': month,
        'total_sessions': sessions.count(),
        'session_dates': [s.date.day for s in sessions],
        'students': student_data,
    }


def update_attendance_summary(student, course):
    """
    Update or create attendance summary for a student in a course.
    
    Args:
        student: User object
        course: Course object
        
    Returns:
        AttendanceSummary: Updated summary object
    """
    summary, created = AttendanceSummary.objects.get_or_create(
        student=student,
        course=course
    )
    return summary.update_summary()


def batch_update_summaries(course):
    """
    Batch update all attendance summaries for a course.
    
    Args:
        course: Course object
    """
    enrollments = Enrollment.objects.filter(
        course=course,
        status=EnrollmentStatus.ACTIVE
    )
    
    for enrollment in enrollments:
        update_attendance_summary(enrollment.student, course)


def get_attendance_trends(course, days=30):
    """
    Get attendance trends for the past N days.
    
    Args:
        course: Course object
        days: Number of days to analyze
        
    Returns:
        list: Daily attendance rates
    """
    from datetime import timedelta
    
    end_date = date.today()
    start_date = end_date - timedelta(days=days)
    
    sessions = AttendanceSession.objects.filter(
        course=course,
        date__gte=start_date,
        date__lte=end_date
    ).order_by('date')
    
    trends = []
    for session in sessions:
        stats = calculate_session_attendance_stats(session)
        trends.append({
            'date': session.date.isoformat(),
            'attendance_rate': float(stats['attendance_rate']),
            'present': stats['present_count'],
            'absent': stats['absent_count'],
            'late': stats['late_count'],
        })
    
    return trends
