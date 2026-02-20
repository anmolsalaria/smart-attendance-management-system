"""
Custom User model with role-based authentication.
"""

from django.contrib.auth.models import AbstractBaseUser, BaseUserManager, PermissionsMixin
from django.db import models
from django.utils import timezone
from django.core.validators import RegexValidator


class UserRole(models.TextChoices):
    """User role choices for the attendance system."""
    STUDENT = 'student', 'Student'
    TEACHER = 'teacher', 'Teacher'
    ADMIN = 'admin', 'Administrator'


class UserManager(BaseUserManager):
    """Custom user manager for the User model."""
    
    def create_user(self, email, password=None, **extra_fields):
        """Create and save a regular user with the given email and password."""
        if not email:
            raise ValueError('The Email field must be set')
        
        email = self.normalize_email(email)
        user = self.model(email=email, **extra_fields)
        user.set_password(password)
        user.save(using=self._db)
        return user
    
    def create_superuser(self, email, password=None, **extra_fields):
        """Create and save a superuser with the given email and password."""
        extra_fields.setdefault('is_staff', True)
        extra_fields.setdefault('is_superuser', True)
        extra_fields.setdefault('is_active', True)
        extra_fields.setdefault('role', UserRole.ADMIN)
        
        if extra_fields.get('is_staff') is not True:
            raise ValueError('Superuser must have is_staff=True.')
        if extra_fields.get('is_superuser') is not True:
            raise ValueError('Superuser must have is_superuser=True.')
        
        return self.create_user(email, password, **extra_fields)
    
    def get_students(self):
        """Return all active students."""
        return self.filter(role=UserRole.STUDENT, is_active=True)
    
    def get_teachers(self):
        """Return all active teachers."""
        return self.filter(role=UserRole.TEACHER, is_active=True)


class User(AbstractBaseUser, PermissionsMixin):
    """
    Custom User model with role-based authentication.
    Uses email as the unique identifier instead of username.
    """
    
    email = models.EmailField(
        'email address',
        unique=True,
        db_index=True,
        error_messages={
            'unique': 'A user with that email already exists.',
        }
    )
    
    first_name = models.CharField('first name', max_length=150)
    last_name = models.CharField('last name', max_length=150)
    
    phone_regex = RegexValidator(
        regex=r'^\+?1?\d{9,15}$',
        message="Phone number must be entered in the format: '+999999999'. Up to 15 digits allowed."
    )
    phone_number = models.CharField(
        'phone number',
        validators=[phone_regex],
        max_length=17,
        blank=True
    )
    
    role = models.CharField(
        'role',
        max_length=10,
        choices=UserRole.choices,
        default=UserRole.STUDENT,
        db_index=True
    )
    
    # Student-specific fields
    student_id = models.CharField(
        'student ID',
        max_length=20,
        unique=True,
        null=True,
        blank=True,
        help_text='Unique identifier for students'
    )
    
    # Teacher-specific fields
    employee_id = models.CharField(
        'employee ID',
        max_length=20,
        unique=True,
        null=True,
        blank=True,
        help_text='Unique identifier for teachers'
    )
    department = models.CharField('department', max_length=100, blank=True)
    
    # Status fields
    is_staff = models.BooleanField(
        'staff status',
        default=False,
        help_text='Designates whether the user can log into this admin site.'
    )
    is_active = models.BooleanField(
        'active',
        default=True,
        help_text='Designates whether this user should be treated as active.'
    )
    is_verified = models.BooleanField(
        'verified',
        default=False,
        help_text='Designates whether this user has verified their email.'
    )
    
    # Timestamps
    date_joined = models.DateTimeField('date joined', default=timezone.now)
    updated_at = models.DateTimeField('updated at', auto_now=True)
    last_login = models.DateTimeField('last login', null=True, blank=True)
    
    objects = UserManager()
    
    USERNAME_FIELD = 'email'
    REQUIRED_FIELDS = ['first_name', 'last_name']
    
    class Meta:
        verbose_name = 'user'
        verbose_name_plural = 'users'
        ordering = ['-date_joined']
        indexes = [
            models.Index(fields=['email', 'role']),
            models.Index(fields=['role', 'is_active']),
        ]
    
    def __str__(self):
        return f"{self.get_full_name()} ({self.email})"
    
    def get_full_name(self):
        """Return the first_name plus the last_name, with a space in between."""
        full_name = f'{self.first_name} {self.last_name}'
        return full_name.strip()
    
    def get_short_name(self):
        """Return the short name for the user."""
        return self.first_name
    
    @property
    def is_student(self):
        """Check if user is a student."""
        return self.role == UserRole.STUDENT
    
    @property
    def is_teacher(self):
        """Check if user is a teacher."""
        return self.role == UserRole.TEACHER
    
    @property
    def is_admin(self):
        """Check if user is an administrator."""
        return self.role == UserRole.ADMIN
    
    def get_identifier(self):
        """Return the appropriate identifier based on role."""
        if self.is_student:
            return self.student_id
        elif self.is_teacher:
            return self.employee_id
        return self.email
