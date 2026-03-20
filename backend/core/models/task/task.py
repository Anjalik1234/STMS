
from django.db import models
from django.contrib.auth.models import AbstractBaseUser, PermissionsMixin
from django.contrib.auth.base_user import BaseUserManager
from django.core.validators import MinValueValidator, MaxValueValidator
from django.utils import timezone
import datetime

class Task(models.Model):
    """Core task entity with full temporal tracking."""
    
    class Status(models.TextChoices):
        BACKLOG = 'backlog', 'Backlog'
        TODO = 'todo', 'To Do'
        IN_PROGRESS = 'in_progress', 'In Progress'
        IN_REVIEW = 'in_review', 'In Review'
        COMPLETED = 'completed', 'Completed'
        CANCELLED = 'cancelled', 'Cancelled'
        BLOCKED = 'blocked', 'Blocked'
    
    class Priority(models.TextChoices):
        LOWEST = 1, 'Lowest'
        LOW = 2, 'Low'
        MEDIUM = 3, 'Medium'
        HIGH = 4, 'High'
        HIGHEST = 5, 'Highest'
    
    # Basic info
    title = models.CharField(max_length=300)
    description = models.TextField()
    task_code = models.CharField(max_length=50, unique=True)
    
    # Hierarchy
    parent_task = models.ForeignKey(
        'self', 
        on_delete=models.CASCADE, 
        null=True, 
        blank=True, 
        related_name='subtasks'
    )
    
    # Assignment
    creator = models.ForeignKey(User, on_delete=models.CASCADE, related_name='created_tasks')
    assignee = models.ForeignKey(
        User, 
        on_delete=models.SET_NULL, 
        null=True, 
        blank=True, 
        related_name='assigned_tasks'
    )
    
    # Skills & complexity
    required_skills = models.JSONField(default=list)
    complexity_score = models.FloatField(
        validators=[MinValueValidator(1), MaxValueValidator(10)],
        default=5,
        help_text="1-10 scale for ML feature"
    )
    estimated_hours = models.FloatField(null=True, blank=True)
    
    # Status & priority
    status = models.CharField(max_length=20, choices=Status.choices, default=Status.BACKLOG)
    priority = models.PositiveSmallIntegerField(choices=Priority.choices, default=Priority.MEDIUM)
    
    # Temporal tracking (critical for ML)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    # Calendar context at creation
    created_date = models.DateField(auto_now_add=True)
    created_calendar = models.ForeignKey(
        WorkCalendar, 
        on_delete=models.SET_NULL, 
        null=True, 
        blank=True,
        related_name='tasks_created'
    )
    
    # Target timeline
    planned_start_date = models.DateField(null=True, blank=True)
    planned_end_date = models.DateField(null=True, blank=True)
    deadline = models.DateTimeField()
    
    # Actual execution timeline
    started_at = models.DateTimeField(null=True, blank=True)
    started_date = models.DateField(null=True, blank=True)
    completed_at = models.DateTimeField(null=True, blank=True)
    completed_date = models.DateField(null=True, blank=True)
    
    # Delay tracking
    is_delayed = models.BooleanField(default=False)
    delay_hours = models.FloatField(default=0)
    delay_reason = models.TextField(blank=True)
    
    # Outcome metrics (ML labels)
    actual_hours = models.FloatField(null=True, blank=True)
    quality_score = models.FloatField(
        null=True, 
        blank=True,
        validators=[MinValueValidator(0), MaxValueValidator(10)],
        help_text="Review score 0-10"
    )
    success_indicator = models.BooleanField(
        null=True, 
        blank=True,
        help_text="Binary success for classification models"
    )
    
    class Meta:
        ordering = ['-created_at']
        indexes = [
            models.Index(fields=['status', 'deadline']),
            models.Index(fields=['assignee', 'status']),
            models.Index(fields=['created_date', 'status']),
            models.Index(fields=['parent_task']),
        ]
