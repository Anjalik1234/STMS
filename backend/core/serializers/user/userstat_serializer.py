from rest_framework import serializers
from django.contrib.auth import authenticate
from django.contrib.auth.password_validation import validate_password
from django.core.exceptions import ValidationError
from django.db.models import Count, Avg, Q
from datetime import datetime, timedelta

from .models import User, Task, Attendance, TaskTimeEntry

class UserStatsSerializer(serializers.Serializer):
    """Aggregated statistics for user analytics."""
    
    # User info
    user_id = serializers.IntegerField()
    employee_id = serializers.CharField()
    full_name = serializers.CharField()
    department = serializers.CharField()
    role = serializers.CharField()
    
    # Temporal features
    tenure_days = serializers.IntegerField()
    join_month = serializers.IntegerField()
    join_quarter = serializers.IntegerField()
    
    # Workload features
    total_tasks_completed = serializers.IntegerField()
    avg_completion_time_days = serializers.FloatField()
    on_time_rate = serializers.FloatField()
    current_active_tasks = serializers.IntegerField()
    
    # Quality features
    avg_quality_score = serializers.FloatField()
    rework_rate = serializers.FloatField()
    
    # Collaboration features
    meeting_attendance_rate = serializers.FloatField()
    avg_participation_score = serializers.FloatField()
    cross_department_collaborations = serializers.IntegerField()
    
    # Skill features
    skill_count = serializers.IntegerField()
    skill_diversity_score = serializers.FloatField()
    top_skills = serializers.ListField(child=serializers.CharField())