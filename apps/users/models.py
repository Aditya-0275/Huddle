from django.db import models
from django.contrib.auth.models import AbstractUser
from django.utils.translation import gettext_lazy as _


class User(AbstractUser):
    """
    Custom User model to support different user roles:
    - Student
    - Teacher
    - Coordinator
    - Parent
    - Principal (Main Admin)
    """
    
    ROLE_CHOICES = [
        ('student', 'Student'),
        ('teacher', 'Teacher'),
        ('coordinator', 'Coordinator'),
        ('parent', 'Parent'),
        ('principal', 'Principal'),
    ]
    
    role = models.CharField(
        max_length=20,
        choices=ROLE_CHOICES,
        default='student'
    )
    phone_number = models.CharField(max_length=15, blank=True, null=True)
    date_of_birth = models.DateField(blank=True, null=True)
    address = models.TextField(blank=True, null=True)
    city = models.CharField(max_length=100, blank=True, null=True)
    state = models.CharField(max_length=100, blank=True, null=True)
    postal_code = models.CharField(max_length=10, blank=True, null=True)
    profile_image = models.ImageField(upload_to='profile_images/', blank=True, null=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    is_active = models.BooleanField(default=True)
    
    class Meta:
        ordering = ['-created_at']
        verbose_name = _('User')
        verbose_name_plural = _('Users')
    
    def __str__(self):
        return f"{self.get_full_name()} ({self.get_role_display()})"
    
    def get_role_display(self):
        return dict(self.ROLE_CHOICES).get(self.role, self.role)


class Student(models.Model):
    """Student-specific information"""
    user = models.OneToOneField(User, on_delete=models.CASCADE, primary_key=True)
    roll_number = models.CharField(max_length=50, unique=True)
    class_section = models.CharField(max_length=50)  # e.g., "10-A", "9-B"
    enrollment_date = models.DateField()
    parent = models.ForeignKey('Parent', on_delete=models.SET_NULL, null=True, blank=True, related_name='students')
    
    class Meta:
        verbose_name = _('Student')
        verbose_name_plural = _('Students')
    
    def __str__(self):
        return f"{self.user.get_full_name()} - {self.roll_number}"


class Teacher(models.Model):
    """Teacher-specific information"""
    user = models.OneToOneField(User, on_delete=models.CASCADE, primary_key=True)
    employee_id = models.CharField(max_length=50, unique=True)
    subject = models.CharField(max_length=100)  # e.g., "Mathematics", "English"
    department = models.CharField(max_length=100)  # e.g., "Science", "Arts"
    qualification = models.CharField(max_length=200)  # e.g., "B.Sc, B.Ed"
    experience_years = models.IntegerField(default=0)
    joining_date = models.DateField()
    
    class Meta:
        verbose_name = _('Teacher')
        verbose_name_plural = _('Teachers')
    
    def __str__(self):
        return f"{self.user.get_full_name()} - {self.subject}"


class Coordinator(models.Model):
    """Coordinator-specific information (Academic or Administrative)"""
    COORDINATOR_TYPE_CHOICES = [
        ('academic', 'Academic Coordinator'),
        ('admin', 'Administrative Coordinator'),
        ('discipline', 'Discipline Coordinator'),
    ]
    
    user = models.OneToOneField(User, on_delete=models.CASCADE, primary_key=True)
    employee_id = models.CharField(max_length=50, unique=True)
    coordinator_type = models.CharField(max_length=20, choices=COORDINATOR_TYPE_CHOICES)
    department = models.CharField(max_length=100)
    responsibility = models.TextField()  # Description of responsibilities
    joining_date = models.DateField()
    
    class Meta:
        verbose_name = _('Coordinator')
        verbose_name_plural = _('Coordinators')
    
    def __str__(self):
        return f"{self.user.get_full_name()} - {self.get_coordinator_type_display()}"


class Parent(models.Model):
    """Parent/Guardian-specific information"""
    RELATIONSHIP_CHOICES = [
        ('mother', 'Mother'),
        ('father', 'Father'),
        ('guardian', 'Guardian'),
        ('other', 'Other'),
    ]
    
    user = models.OneToOneField(User, on_delete=models.CASCADE, primary_key=True)
    relationship_to_student = models.CharField(max_length=20, choices=RELATIONSHIP_CHOICES)
    occupation = models.CharField(max_length=100, blank=True, null=True)
    emergency_contact = models.CharField(max_length=15, blank=True, null=True)
    
    class Meta:
        verbose_name = _('Parent')
        verbose_name_plural = _('Parents')
    
    def __str__(self):
        return f"{self.user.get_full_name()} ({self.get_relationship_to_student_display()})"


class Principal(models.Model):
    """Principal/Main Admin-specific information"""
    user = models.OneToOneField(User, on_delete=models.CASCADE, primary_key=True)
    employee_id = models.CharField(max_length=50, unique=True)
    qualification = models.CharField(max_length=200)
    experience_years = models.IntegerField(default=0)
    joining_date = models.DateField()
    school_name = models.CharField(max_length=200)
    
    class Meta:
        verbose_name = _('Principal')
        verbose_name_plural = _('Principals')
    
    def __str__(self):
        return f"{self.user.get_full_name()} - Principal"
