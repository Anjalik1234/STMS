
from django.db import models
from django.contrib.auth.models import AbstractBaseUser, PermissionsMixin
from django.contrib.auth.base_user import BaseUserManager
from django.core.validators import MinValueValidator, MaxValueValidator
from django.utils import timezone
import datetime

class User(AbstractBaseUser, PermissionsMixin):
    """Custom user model for STMS project with role-based access."""
    
    class Role(models.TextChoices):
        ADMIN = 'admin', 'Admin'
        MANAGER = 'manager', 'Manager'
        TEAM_LEAD = 'team_lead', 'Team Lead'
        MEMBER = 'member', 'Member'
    
    class EmploymentType(models.TextChoices):
        FULL_TIME = 'full_time', 'Full Time'
        PART_TIME = 'part_time', 'Part Time'
        CONTRACT = 'contract', 'Contract'
        INTERN = 'intern', 'Intern'
    
    # Authentication fields
    email = models.EmailField(unique=True)
    employee_id = models.CharField(max_length=50, unique=True)
    
    # Profile info
    first_name = models.CharField(max_length=100)
    last_name = models.CharField(max_length=100)
    phone = models.CharField(max_length=20, blank=True)
    department = models.CharField(max_length=100)
    designation = models.CharField(max_length=100)
    
    # Role & status
    role = models.CharField(max_length=20, choices=Role.choices, default=Role.MEMBER)
    employment_type = models.CharField(max_length=20, choices=EmploymentType.choices, default=EmploymentType.FULL_TIME)
    is_active = models.BooleanField(default=True)
    is_staff = models.BooleanField(default=False)
    
    # Temporal fields for ML
    date_joined = models.DateField(default=timezone.now)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    # Skills & resume (cold-start data)
    resume_text = models.TextField(blank=True, help_text="Raw resume for NLP processing")
    extracted_skills = models.JSONField(default=list, help_text="AI-extracted skills from resume")
    declared_skills = models.JSONField(default=list, help_text="Self-reported skills")
    
    # Work schedule preferences (for task assignment optimization)
    preferred_work_start = models.TimeField(default=datetime.time(9, 0))
    preferred_work_end = models.TimeField(default=datetime.time(17, 0))
    timezone = models.CharField(max_length=50, default='UTC')
    
    USERNAME_FIELD = 'email'
    REQUIRED_FIELDS = ['first_name', 'last_name', 'employee_id']
    
    objects = UserManager()
    
    class Meta:
        indexes = [
            models.Index(fields=['role', 'department', 'is_active']),
            models.Index(fields=['date_joined']),
        ]
    
    def __str__(self):
        return f"{self.employee_id} - {self.get_full_name()}"
    
    def get_full_name(self):
        return f"{self.first_name} {self.last_name}"

