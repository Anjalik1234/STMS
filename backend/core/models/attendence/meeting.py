
from django.db import models
from django.contrib.auth.models import AbstractBaseUser, PermissionsMixin
from django.contrib.auth.base_user import BaseUserManager
from django.core.validators import MinValueValidator, MaxValueValidator
from django.utils import timezone
import datetime



class Meeting(models.Model):
    """Meeting entity with full temporal and participation tracking."""
    
    class MeetingType(models.TextChoices):
        STANDUP = 'standup', 'Daily Standup'
        SPRINT_PLANNING = 'sprint_planning', 'Sprint Planning'
        REVIEW = 'review', 'Review'
        RETROSPECTIVE = 'retrospective', 'Retrospective'
        ONE_ON_ONE = 'one_on_one', 'One-on-One'
        CLIENT_CALL = 'client_call', 'Client Call'
        WORKSHOP = 'workshop', 'Workshop'
        OTHER = 'other', 'Other'
    
    title = models.CharField(max_length=200)
    description = models.TextField(blank=True)
    meeting_type = models.CharField(
        max_length=20, 
        choices=MeetingType.choices, 
        default=MeetingType.OTHER
    )
    
    # Organizers
    organizer = models.ForeignKey(User, on_delete=models.CASCADE, related_name='organized_meetings')
    attendees = models.ManyToManyField(User, through='Attendance', related_name='meetings')
    
    # Temporal scheduling
    scheduled_date = models.DateField()
    start_time = models.DateTimeField()
    end_time = models.DateTimeField()
    duration_minutes = models.PositiveIntegerField()
    
    # Calendar context
    calendar = models.ForeignKey(
        WorkCalendar, 
        on_delete=models.SET_NULL, 
        null=True, 
        blank=True
    )
    
    # Meeting characteristics
    is_recurring = models.BooleanField(default=False)
    recurrence_pattern = models.CharField(max_length=100, blank=True)  # "weekly", "daily", etc.
    
    # Link to work
    related_task = models.ForeignKey(
        Task, 
        on_delete=models.SET_NULL, 
        null=True, 
        blank=True,
        related_name='meetings'
    )
    
    # Outcome
    meeting_notes = models.TextField(blank=True)
    action_items_count = models.PositiveIntegerField(default=0)
    completed_action_items = models.PositiveIntegerField(default=0)
    
    created_at = models.DateTimeField(auto_now_add=True)
    
    class Meta:
        indexes = [
            models.Index(fields=['scheduled_date', 'start_time']),
            models.Index(fields=['organizer', 'scheduled_date']),
            models.Index(fields=['meeting_type', 'scheduled_date']),
        ]
