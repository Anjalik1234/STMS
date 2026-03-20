
from django.db import models
from django.contrib.auth.models import AbstractBaseUser, PermissionsMixin
from django.contrib.auth.base_user import BaseUserManager
from django.core.validators import MinValueValidator, MaxValueValidator
from django.utils import timezone
import datetime


class Attendance(models.Model):
    """Individual attendance with granular participation metrics."""
    
    meeting = models.ForeignKey(Meeting, on_delete=models.CASCADE, related_name='attendances')
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='attendances')
    
    # Response status
    response_status = models.CharField(
        max_length=20,
        choices=[
            ('pending', 'Pending'),
            ('accepted', 'Accepted'),
            ('declined', 'Declined'),
            ('tentative', 'Tentative'),
        ],
        default='pending'
    )
    
    # Actual attendance
    attended = models.BooleanField(default=False)
    joined_at = models.DateTimeField(null=True, blank=True)
    left_at = models.DateTimeField(null=True, blank=True)
    attendance_duration_minutes = models.PositiveIntegerField(null=True, blank=True)
    
    # Engagement metrics
    participation_score = models.FloatField(
        null=True,
        blank=True,
        validators=[MinValueValidator(0), MaxValueValidator(10)],
        help_text="Based on speaking time, reactions, notes"
    )
    spoke_count = models.PositiveIntegerField(default=0)
    chat_messages_count = models.PositiveIntegerField(default=0)
    screen_share_minutes = models.PositiveIntegerField(default=0)
    
    # For future NLP analysis
    contributions_summary = models.TextField(blank=True)
    
    class Meta:
        unique_together = ['meeting', 'user']
        indexes = [
            models.Index(fields=['user', 'attended', 'response_status']),
            models.Index(fields=['meeting', 'participation_score']),
        ]