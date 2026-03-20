
from django.db import models
from django.contrib.auth.models import AbstractBaseUser, PermissionsMixin
from django.contrib.auth.base_user import BaseUserManager
from django.core.validators import MinValueValidator, MaxValueValidator
from django.utils import timezone
import datetime

class TaskTimeEntry(models.Model):
    """
    Granular time tracking for behavioral pattern analysis.
    Captures when users actually work on tasks (not just estimates).
    """
    
    task = models.ForeignKey(Task, on_delete=models.CASCADE, related_name='time_entries')
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='time_entries')
    
    # When work happened
    start_time = models.DateTimeField()
    end_time = models.DateTimeField(null=True, blank=True)
    duration_minutes = models.PositiveIntegerField(null=True, blank=True)
    
    # Calendar context
    work_date = models.DateField()
    calendar = models.ForeignKey(
        WorkCalendar, 
        on_delete=models.SET_NULL, 
        null=True, 
        blank=True
    )
    
    # Temporal features for ML
    start_hour = models.PositiveSmallIntegerField(null=True, blank=True)
    day_of_week = models.PositiveSmallIntegerField(null=True, blank=True)
    is_weekend = models.BooleanField(default=False)
    is_after_hours = models.BooleanField(default=False, help_text="Outside 9-5")
    
    # Work context
    description = models.TextField(blank=True)
    is_billable = models.BooleanField(default=True)
    
    class Meta:
        indexes = [
            models.Index(fields=['user', 'work_date']),
            models.Index(fields=['task', 'start_time']),
            models.Index(fields=['start_hour', 'day_of_week']),
        ]
    
    def save(self, *args, **kwargs):
        if self.start_time and not self.work_date:
            self.work_date = self.start_time.date()
            self.start_hour = self.start_time.hour
            self.day_of_week = self.start_time.weekday()
            self.is_weekend = self.day_of_week >= 5
        if self.start_time and self.end_time and not self.duration_minutes:
            self.duration_minutes = (self.end_time - self.start_time).seconds // 60
        super().save(*args, **kwargs)


# ==================== MEETINGS & ATTENDANCE ====================
