"""
Utility functions for generating reports.
"""

import csv
import io
from datetime import date, timedelta
from decimal import Decimal
from calendar import monthrange
from django.utils import timezone

from attendance.models import AttendanceSession, AttendanceRecord, AttendanceStatus
from courses.models import Course, Enrollment, EnrollmentStatus


def generate_course_attendance_csv(course, start_date=None, end_date=None):
    """
    Generate a CSV file for course attendance.
    
    Args:
        course: Course object
        start_date: Start date for the report
        end_date: End date for the report
        
    Returns:
        StringIO: CSV file content
    """
    output = io.StringIO()
    writer = csv.writer(output)
    
    # Get sessions
    sessions = AttendanceSession.objects.filter(course=course)
    if start_date:
        sessions = sessions.filter(date__gte=start_date)
    if end_date:
        sessions = sessions.filter(date__lte=end_date)
    sessions = sessions.order_by('date')
    
    # Get enrolled students
    enrollments = Enrollment.objects.filter(
        course=course,
        status=EnrollmentStatus.ACTIVE
    ).select_related('student').order_by('student__last_name')
    
    # Create header row
    header = ['Student ID', 'Student Name', 'Email']
    for session in sessions:
        header.append(session.date.strftime('%Y-%m-%d'))
    header.extend(['Present', 'Absent', 'Late', 'Excused', 'Total', 'Percentage'])
    writer.writerow(header)
    
    # Create data rows
    for enrollment in enrollments:
        student = enrollment.student
        row = [
            student.student_id or '',
            student.get_full_name(),
            student.email
        ]
        
        # Get attendance for each session
        present_count = 0
        absent_count = 0
        late_count = 0
        excused_count = 0
        
        for session in sessions:
            try:
                record = AttendanceRecord.objects.get(
                    session=session,
                    student=student
                )
                status = record.status
                
                if status == AttendanceStatus.PRESENT:
                    row.append('P')
                    present_count += 1
                elif status == AttendanceStatus.ABSENT:
                    row.append('A')
                    absent_count += 1
                elif status == AttendanceStatus.LATE:
                    row.append('L')
                    late_count += 1
                elif status == AttendanceStatus.EXCUSED:
                    row.append('E')
                    excused_count += 1
            except AttendanceRecord.DoesNotExist:
                row.append('-')
        
        total = sessions.count()
        attended = present_count + late_count + excused_count
        percentage = (attended / total * 100) if total > 0 else 0
        
        row.extend([
            present_count, absent_count, late_count, excused_count,
            total, f'{percentage:.2f}%'
        ])
        writer.writerow(row)
    
    output.seek(0)
    return output


def generate_student_attendance_csv(student):
    """
    Generate a CSV file for a student's attendance across all courses.
    
    Args:
        student: User object (student)
        
    Returns:
        StringIO: CSV file content
    """
    output = io.StringIO()
    writer = csv.writer(output)
    
    # Header
    writer.writerow([
        'Course Code', 'Course Name', 'Teacher',
        'Total Sessions', 'Present', 'Absent', 'Late', 'Excused',
        'Attendance Percentage'
    ])
    
    # Get enrolled courses
    enrollments = Enrollment.objects.filter(
        student=student,
        status=EnrollmentStatus.ACTIVE
    ).select_related('course', 'course__teacher')
    
    for enrollment in enrollments:
        course = enrollment.course
        
        records = AttendanceRecord.objects.filter(
            student=student,
            session__course=course
        )
        
        total = records.count()
        present = records.filter(status=AttendanceStatus.PRESENT).count()
        absent = records.filter(status=AttendanceStatus.ABSENT).count()
        late = records.filter(status=AttendanceStatus.LATE).count()
        excused = records.filter(status=AttendanceStatus.EXCUSED).count()
        
        attended = present + late + excused
        percentage = (attended / total * 100) if total > 0 else 0
        
        writer.writerow([
            course.code,
            course.name,
            course.teacher.get_full_name(),
            total, present, absent, late, excused,
            f'{percentage:.2f}%'
        ])
    
    output.seek(0)
    return output


def generate_monthly_report_csv(course, year, month):
    """
    Generate a monthly attendance report CSV.
    
    Args:
        course: Course object
        year: Year (integer)
        month: Month (1-12)
        
    Returns:
        StringIO: CSV file content
    """
    output = io.StringIO()
    writer = csv.writer(output)
    
    # Get sessions for the month
    sessions = AttendanceSession.objects.filter(
        course=course,
        date__year=year,
        date__month=month
    ).order_by('date')
    
    # Get enrolled students
    enrollments = Enrollment.objects.filter(
        course=course,
        status=EnrollmentStatus.ACTIVE
    ).select_related('student').order_by('student__last_name')
    
    # Get number of days in month
    _, days_in_month = monthrange(year, month)
    
    # Create header
    header = ['Student ID', 'Student Name']
    for day in range(1, days_in_month + 1):
        header.append(str(day))
    header.extend(['Total Sessions', 'Present', 'Absent', 'Late', 'Excused', 'Percentage'])
    writer.writerow(header)
    
    # Create session lookup by day
    session_by_day = {s.date.day: s for s in sessions}
    
    # Create data rows
    for enrollment in enrollments:
        student = enrollment.student
        row = [student.student_id or '', student.get_full_name()]
        
        present_count = 0
        absent_count = 0
        late_count = 0
        excused_count = 0
        session_count = 0
        
        for day in range(1, days_in_month + 1):
            session = session_by_day.get(day)
            if session:
                session_count += 1
                try:
                    record = AttendanceRecord.objects.get(
                        session=session,
                        student=student
                    )
                    if record.status == AttendanceStatus.PRESENT:
                        row.append('P')
                        present_count += 1
                    elif record.status == AttendanceStatus.ABSENT:
                        row.append('A')
                        absent_count += 1
                    elif record.status == AttendanceStatus.LATE:
                        row.append('L')
                        late_count += 1
                    elif record.status == AttendanceStatus.EXCUSED:
                        row.append('E')
                        excused_count += 1
                except AttendanceRecord.DoesNotExist:
                    row.append('-')
            else:
                row.append('')
        
        attended = present_count + late_count + excused_count
        percentage = (attended / session_count * 100) if session_count > 0 else 0
        
        row.extend([
            session_count, present_count, absent_count,
            late_count, excused_count, f'{percentage:.2f}%'
        ])
        writer.writerow(row)
    
    output.seek(0)
    return output


def generate_low_attendance_report_csv(course, threshold=75):
    """
    Generate a CSV report of students with attendance below threshold.
    
    Args:
        course: Course object
        threshold: Minimum attendance percentage
        
    Returns:
        StringIO: CSV file content
    """
    output = io.StringIO()
    writer = csv.writer(output)
    
    # Header
    writer.writerow([
        'Student ID', 'Student Name', 'Email',
        'Total Sessions', 'Attended', 'Attendance Percentage',
        'Below Threshold By'
    ])
    
    # Get enrolled students
    enrollments = Enrollment.objects.filter(
        course=course,
        status=EnrollmentStatus.ACTIVE
    ).select_related('student')
    
    total_sessions = AttendanceSession.objects.filter(course=course).count()
    
    for enrollment in enrollments:
        student = enrollment.student
        
        attended = AttendanceRecord.objects.filter(
            student=student,
            session__course=course,
            status__in=[AttendanceStatus.PRESENT, AttendanceStatus.LATE, AttendanceStatus.EXCUSED]
        ).count()
        
        percentage = (attended / total_sessions * 100) if total_sessions > 0 else 0
        
        if percentage < threshold:
            below_by = threshold - percentage
            writer.writerow([
                student.student_id or '',
                student.get_full_name(),
                student.email,
                total_sessions,
                attended,
                f'{percentage:.2f}%',
                f'{below_by:.2f}%'
            ])
    
    output.seek(0)
    return output


def generate_session_attendance_csv(session):
    """
    Generate a CSV for a specific attendance session.
    
    Args:
        session: AttendanceSession object
        
    Returns:
        StringIO: CSV file content
    """
    output = io.StringIO()
    writer = csv.writer(output)
    
    # Header with session info
    writer.writerow(['Course:', f'{session.course.code} - {session.course.name}'])
    writer.writerow(['Date:', session.date.strftime('%Y-%m-%d')])
    writer.writerow(['Topic:', session.topic or 'N/A'])
    writer.writerow([])
    
    # Attendance data header
    writer.writerow(['Student ID', 'Student Name', 'Email', 'Status', 'Time Marked', 'Remarks'])
    
    # Get records
    records = session.records.select_related('student').order_by('student__last_name')
    
    for record in records:
        writer.writerow([
            record.student.student_id or '',
            record.student.get_full_name(),
            record.student.email,
            record.get_status_display(),
            record.marked_at.strftime('%Y-%m-%d %H:%M:%S'),
            record.remarks
        ])
    
    # Summary
    writer.writerow([])
    writer.writerow(['Summary'])
    writer.writerow(['Present:', session.records.filter(status=AttendanceStatus.PRESENT).count()])
    writer.writerow(['Absent:', session.records.filter(status=AttendanceStatus.ABSENT).count()])
    writer.writerow(['Late:', session.records.filter(status=AttendanceStatus.LATE).count()])
    writer.writerow(['Excused:', session.records.filter(status=AttendanceStatus.EXCUSED).count()])
    writer.writerow(['Total:', session.records.count()])
    
    output.seek(0)
    return output


def get_monthly_summary(course, year, month):
    """
    Get summary statistics for a month.
    
    Args:
        course: Course object
        year: Year
        month: Month (1-12)
        
    Returns:
        dict: Monthly summary data
    """
    sessions = AttendanceSession.objects.filter(
        course=course,
        date__year=year,
        date__month=month
    )
    
    total_sessions = sessions.count()
    
    enrolled_count = Enrollment.objects.filter(
        course=course,
        status=EnrollmentStatus.ACTIVE
    ).count()
    
    records = AttendanceRecord.objects.filter(session__in=sessions)
    
    total_possible = total_sessions * enrolled_count
    present = records.filter(status=AttendanceStatus.PRESENT).count()
    absent = records.filter(status=AttendanceStatus.ABSENT).count()
    late = records.filter(status=AttendanceStatus.LATE).count()
    excused = records.filter(status=AttendanceStatus.EXCUSED).count()
    
    attended = present + late + excused
    average = (attended / total_possible * 100) if total_possible > 0 else 0
    
    return {
        'year': year,
        'month': month,
        'total_sessions': total_sessions,
        'enrolled_students': enrolled_count,
        'total_possible_attendance': total_possible,
        'present_count': present,
        'absent_count': absent,
        'late_count': late,
        'excused_count': excused,
        'average_attendance_percentage': round(average, 2),
    }


def get_weekly_summary(course, start_date):
    """
    Get summary statistics for a week starting from start_date.
    
    Args:
        course: Course object
        start_date: Start date of the week
        
    Returns:
        dict: Weekly summary data
    """
    end_date = start_date + timedelta(days=6)
    
    sessions = AttendanceSession.objects.filter(
        course=course,
        date__gte=start_date,
        date__lte=end_date
    )
    
    total_sessions = sessions.count()
    
    enrolled_count = Enrollment.objects.filter(
        course=course,
        status=EnrollmentStatus.ACTIVE
    ).count()
    
    records = AttendanceRecord.objects.filter(session__in=sessions)
    
    total_possible = total_sessions * enrolled_count
    present = records.filter(status=AttendanceStatus.PRESENT).count()
    absent = records.filter(status=AttendanceStatus.ABSENT).count()
    late = records.filter(status=AttendanceStatus.LATE).count()
    excused = records.filter(status=AttendanceStatus.EXCUSED).count()
    
    attended = present + late + excused
    average = (attended / total_possible * 100) if total_possible > 0 else 0
    
    return {
        'start_date': start_date.isoformat(),
        'end_date': end_date.isoformat(),
        'total_sessions': total_sessions,
        'enrolled_students': enrolled_count,
        'present_count': present,
        'absent_count': absent,
        'late_count': late,
        'excused_count': excused,
        'average_attendance_percentage': round(average, 2),
    }
