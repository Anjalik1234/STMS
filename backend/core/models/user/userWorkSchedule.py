
from django.db import models
from django.contrib.auth.models import AbstractBaseUser, PermissionsMixin
from django.contrib.auth.base_user import BaseUserManager
from django.core.validators import MinValueValidator, MaxValueValidator
from django.utils import timezone
import datetime


class UserWorkSchedule(models.Model):
    """
    Individual user schedule variations from standard calendar.
    Captures actual working patterns for behavioral analysis.
    """
    
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='work_schedules')
    date = models.DateField()
    
    # Actual vs expected
    planned_start = models.TimeField()
    planned_end = models.TimeField()
    actual_start = models.TimeField(null=True, blank=True)
    actual_end = models.TimeField(null=True, blank=True)
    
    # Status
    is_present = models.BooleanField(default=True)
    is_remote = models.BooleanField(default=False)
    is_on_leave = models.BooleanField(default=False)
    leave_type = models.CharField(max_length=50, blank=True)  # sick, vacation, etc.
    
    # Workload metrics
    planned_task_hours = models.FloatField(default=8)
    actual_task_hours = models.FloatField(default=0)
    break_duration_minutes = models.PositiveIntegerField(default=60)
    
    # Calendar link
    calendar = models.ForeignKey(WorkCalendar, on_delete=models.SET_NULL, null=True, blank=True)
    
    class Meta:
        unique_together = ['user', 'date']
        indexes = [
            models.Index(fields=['user', 'date']),
            models.Index(fields=['date', 'is_present']),
        ]

