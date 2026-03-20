
from django.db import models
from django.contrib.auth.models import AbstractBaseUser, PermissionsMixin
from django.contrib.auth.base_user import BaseUserManager
from django.core.validators import MinValueValidator, MaxValueValidator
from django.utils import timezone
import datetime

class UserActivityLog(models.Model):
    """
    Granular activity tracking for behavioral pattern recognition.
    Captures login patterns, active hours, and work rhythms.
    """
    
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='activity_logs')
    date = models.DateField()
    calendar = models.ForeignKey(
        WorkCalendar, 
        on_delete=models.SET_NULL, 
        null=True, 
        blank=True
    )
    
    # Login/Session patterns
    first_login_at = models.DateTimeField(null=True, blank=True)
    last_activity_at = models.DateTimeField(null=True, blank=True)
    total_active_minutes = models.PositiveIntegerField(default=0)
    session_count = models.PositiveSmallIntegerField(default=0)
    
    # Work pattern features
    tasks_viewed = models.PositiveIntegerField(default=0)
    tasks_updated = models.PositiveIntegerField(default=0)
    comments_posted = models.PositiveIntegerField(default=0)
    meetings_attended = models.PositiveIntegerField(default=0)
    
    # Temporal distribution (hourly buckets for heatmap analysis)
    # Stores {9: 60, 10: 45, 11: 0, ...} meaning active 60 mins at 9am, 45 at 10am
    hourly_activity_distribution = models.JSONField(default=dict)
    
    # Derived behavioral features
    peak_productivity_hour = models.PositiveSmallIntegerField(null=True, blank=True)
    is_streak_day = models.BooleanField(default=False, help_text="Consecutive active days")
    
    class Meta:
        unique_together = ['user', 'date']
        indexes = [
            models.Index(fields=['user', 'date']),
            models.Index(fields=['date', 'peak_productivity_hour']),
        ]