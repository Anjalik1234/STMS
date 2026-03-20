from rest_framework import serializers
from django.contrib.auth import authenticate
from django.contrib.auth.password_validation import validate_password
from django.core.exceptions import ValidationError
from django.db.models import Count, Avg, Q
from datetime import datetime, timedelta

from .models import User, Task, Attendance, TaskTimeEntry

class UserDetailSerializer(serializers.ModelSerializer):
    """Detailed user serializer with all fields."""
    
    full_name = serializers.CharField(source='get_full_name', read_only=True)
    tenure_days = serializers.SerializerMethodField()
    current_workload = serializers.SerializerMethodField()
    performance_summary = serializers.SerializerMethodField()
    
    class Meta:
        model = User
        fields = [
            # Identification
            'id',
            'employee_id',
            'email',
            # Profile
            'first_name',
            'last_name',
            'full_name',
            'phone',
            'department',
            'designation',
            # Role & Status
            'role',
            'employment_type',
            'is_active',
            'is_staff',
            # Temporal
            'date_joined',
            'tenure_days',
            'created_at',
            'updated_at',
            # Skills
            'resume_text',
            'extracted_skills',
            'declared_skills',
            # Schedule
            'preferred_work_start',
            'preferred_work_end',
            'timezone',
            # Computed
            'current_workload',
            'performance_summary',
        ]
        read_only_fields = ['id', 'employee_id', 'email', 'created_at', 'updated_at', 'tenure_days']
        extra_kwargs = {
            'resume_text': {'write_only': True},  # Sensitive, only for ML processing
        }
    
    def get_tenure_days(self, obj: User) -> int:
        return (datetime.now().date() - obj.date_joined).days
    
    def get_current_workload(self, obj: User) -> dict:
        """Calculate current task workload."""
        active_tasks = Task.objects.filter(
            assignee=obj,
            status__in=['todo', 'in_progress', 'in_review']
        ).count()
        
        overdue_tasks = Task.objects.filter(
            assignee=obj,
            status__in=['todo', 'in_progress', 'in_review'],
            deadline__lt=datetime.now()
        ).count()
        
        return {
            'active_tasks': active_tasks,
            'overdue_tasks': overdue_tasks,
            'capacity_status': 'overloaded' if active_tasks > 5 else 'busy' if active_tasks > 3 else 'available'
        }
    
    def get_performance_summary(self, obj: User) -> dict:
        """Calculate performance metrics for ML features."""
        # Task completion stats
        completed_tasks = Task.objects.filter(
            assignee=obj,
            status='completed'
        )
        
        total_completed = completed_tasks.count()
        on_time = completed_tasks.filter(is_delayed=False).count()
        
        # Attendance stats
        attendance_records = Attendance.objects.filter(user=obj)
        total_meetings = attendance_records.count()
        attended = attendance_records.filter(attended=True).count()
        
        # Time tracking
        time_entries = TaskTimeEntry.objects.filter(user=obj)
        total_hours = sum(entry.duration_minutes or 0 for entry in time_entries) / 60
        
        return {
            'tasks_completed': total_completed,
            'on_time_completion_rate': round((on_time / total_completed * 100), 2) if total_completed > 0 else 0,
            'attendance_rate': round((attended / total_meetings * 100), 2) if total_meetings > 0 else 0,
            'total_hours_logged': round(total_hours, 2),
        }