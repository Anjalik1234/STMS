from django.db import models
from django.contrib.auth.models import AbstractBaseUser, PermissionsMixin
from django.contrib.auth.base_user import BaseUserManager
from django.core.validators import MinValueValidator, MaxValueValidator
from django.utils import timezone
import datetime

# ==================== CALENDAR/TEMPORAL ENTITIES (For ML Features) ====================

class WorkCalendar(models.Model):
    """
    Organizational calendar capturing temporal patterns for ML.
    Tracks working days, holidays, and special events that affect productivity.
    """
    
    class DayType(models.TextChoices):
        WORKDAY = 'workday', 'Workday'
        WEEKEND = 'weekend', 'Weekend'
        HOLIDAY = 'holiday', 'Holiday'
        COMPANY_EVENT = 'company_event', 'Company Event'
        REMOTE_DAY = 'remote_day', 'Remote Work Day'
        HALF_DAY = 'half_day', 'Half Day'
    
    date = models.DateField(unique=True)
    day_type = models.CharField(max_length=20, choices=DayType.choices, default=DayType.WORKDAY)
    
    # Temporal features for ML
    day_of_week = models.PositiveSmallIntegerField(help_text="0=Monday, 6=Sunday")
    day_of_month = models.PositiveSmallIntegerField()
    day_of_year = models.PositiveSmallIntegerField()
    week_of_year = models.PositiveSmallIntegerField()
    month = models.PositiveSmallIntegerField()
    quarter = models.PositiveSmallIntegerField()
    year = models.PositiveIntegerField()
    
    is_month_start = models.BooleanField(default=False)
    is_month_end = models.BooleanField(default=False)
    is_quarter_start = models.BooleanField(default=False)
    is_quarter_end = models.BooleanField(default=False)
    is_year_start = models.BooleanField(default=False)
    is_year_end = models.BooleanField(default=False)
    
    # Seasonal indicators
    SEASON_CHOICES = [
        (1, 'Winter'), (2, 'Spring'), (3, 'Summer'), (4, 'Fall')
    ]
    season = models.PositiveSmallIntegerField(choices=SEASON_CHOICES)
    
    # Business context
    description = models.CharField(max_length=200, blank=True)  # Holiday name, event description
    expected_productivity_factor = models.FloatField(
        default=1.0,
        validators=[MinValueValidator(0), MaxValueValidator(2)],
        help_text="Multiplier for expected productivity (0.5 for low, 1.5 for high energy periods)"
    )
    
    class Meta:
        ordering = ['-date']
        indexes = [
            models.Index(fields=['date', 'day_type']),
            models.Index(fields=['month', 'year']),
            models.Index(fields=['quarter', 'year']),
        ]
    
    def save(self, *args, **kwargs):
        # Auto-calculate temporal features
        if not self.day_of_week:
            self.day_of_week = self.date.weekday()
            self.day_of_month = self.date.day
            self.day_of_year = self.date.timetuple().tm_yday
            self.week_of_year = self.date.isocalendar()[1]
            self.month = self.date.month
            self.quarter = (self.date.month - 1) // 3 + 1
            self.year = self.date.year
            self.is_month_start = self.date.day == 1
            self.is_month_end = self.date.day == self._last_day_of_month()
            self.is_quarter_start = self.date.month in [1, 4, 7, 10] and self.date.day == 1
            self.is_quarter_end = self.date.month in [3, 6, 9, 12] and self.is_month_end
            self.is_year_start = self.date.month == 1 and self.date.day == 1
            self.is_year_end = self.date.month == 12 and self.date.day == 31
            self.season = (self.date.month % 12 + 3) // 3
        super().save(*args, **kwargs)
    
    def _last_day_of_month(self):
        next_month = self.date.replace(day=28) + datetime.timedelta(days=4)
        return (next_month - datetime.timedelta(days=next_month.day)).day