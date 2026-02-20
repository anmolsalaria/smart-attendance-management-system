"""
Custom permissions for role-based access control.
"""

from rest_framework import permissions


class IsAdminUser(permissions.BasePermission):
    """
    Allows access only to admin users.
    """
    message = 'Only administrators can perform this action.'
    
    def has_permission(self, request, view):
        return bool(
            request.user and
            request.user.is_authenticated and
            request.user.is_admin
        )


class IsTeacher(permissions.BasePermission):
    """
    Allows access only to teacher users.
    """
    message = 'Only teachers can perform this action.'
    
    def has_permission(self, request, view):
        return bool(
            request.user and
            request.user.is_authenticated and
            request.user.is_teacher
        )


class IsStudent(permissions.BasePermission):
    """
    Allows access only to student users.
    """
    message = 'Only students can perform this action.'
    
    def has_permission(self, request, view):
        return bool(
            request.user and
            request.user.is_authenticated and
            request.user.is_student
        )


class IsTeacherOrAdmin(permissions.BasePermission):
    """
    Allows access to teachers and admins.
    """
    message = 'Only teachers and administrators can perform this action.'
    
    def has_permission(self, request, view):
        return bool(
            request.user and
            request.user.is_authenticated and
            (request.user.is_teacher or request.user.is_admin)
        )


class IsOwnerOrTeacherOrAdmin(permissions.BasePermission):
    """
    Object-level permission to allow owners, teachers, and admins to access an object.
    """
    message = 'You do not have permission to access this resource.'
    
    def has_object_permission(self, request, view, obj):
        # Admin and teachers have full access
        if request.user.is_admin or request.user.is_teacher:
            return True
        
        # Check if object has user attribute
        if hasattr(obj, 'user'):
            return obj.user == request.user
        
        # Check if object has student attribute
        if hasattr(obj, 'student'):
            return obj.student == request.user
        
        return False


class IsCourseTeacher(permissions.BasePermission):
    """
    Permission to check if the user is the teacher of the course.
    """
    message = 'You must be the teacher of this course to perform this action.'
    
    def has_object_permission(self, request, view, obj):
        # Admin has full access
        if request.user.is_admin:
            return True
        
        # Check if user is the teacher of the course
        if hasattr(obj, 'teacher'):
            return obj.teacher == request.user
        
        # For enrollment or attendance records
        if hasattr(obj, 'course'):
            return obj.course.teacher == request.user
        
        return False


class ReadOnlyOrTeacherOrAdmin(permissions.BasePermission):
    """
    Allow read-only access for all authenticated users,
    but write access only for teachers and admins.
    """
    
    def has_permission(self, request, view):
        if request.method in permissions.SAFE_METHODS:
            return request.user and request.user.is_authenticated
        
        return bool(
            request.user and
            request.user.is_authenticated and
            (request.user.is_teacher or request.user.is_admin)
        )


class IsEnrolledOrTeacherOrAdmin(permissions.BasePermission):
    """
    Permission to check if the student is enrolled in the course or is a teacher/admin.
    """
    message = 'You must be enrolled in this course or be a teacher/admin.'
    
    def has_object_permission(self, request, view, obj):
        # Admin and teachers have full access
        if request.user.is_admin or request.user.is_teacher:
            return True
        
        # Check if student is enrolled
        if request.user.is_student:
            from courses.models import Enrollment
            course = obj if hasattr(obj, 'code') else getattr(obj, 'course', None)
            if course:
                return Enrollment.objects.filter(
                    student=request.user,
                    course=course,
                    status='active'
                ).exists()
        
        return False
