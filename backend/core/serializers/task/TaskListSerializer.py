from rest_framework import serializers
from django.utils import timezone
from datetime import timedelta

class TaskListSerializer(serializers.ModelSerializer):
    """Optimized serializer for task lists with essential fields."""
    
    status_display = serializers.CharField(source='get_status_display', read_only=True)
    priority_display = serializers.CharField(source='get_priority_display', read_only=True)
    
    # Nested minimal user info
    assignee = UserListSerializer(read_only=True)
    creator = serializers.SerializerMethodField()
    parent_task = TaskMinimalSerializer(read_only=True)
    
    # Temporal indicators
    is_overdue = serializers.SerializerMethodField()
    days_until_deadline = serializers.SerializerMethodField()
    progress_indicator = serializers.SerializerMethodField()
    
    # Subtask count
    subtask_count = serializers.SerializerMethodField()
    
    class Meta:
        model = Task
        fields = [
            'id', 'title', 'task_code', 'description',
            'status', 'status_display', 'priority', 'priority_display',
            'assignee', 'creator', 'parent_task',
            'deadline', 'is_overdue', 'days_until_deadline',
            'estimated_hours', 'actual_hours',
            'progress_indicator', 'subtask_count',
            'created_at', 'updated_at'
        ]
    
    def get_creator(self, obj):
        return {
            'id': obj.creator.id,
            'full_name': obj.creator.get_full_name(),
            'employee_id': obj.creator.employee_id
        }
    
    def get_is_overdue(self, obj):
        if obj.deadline and obj.status not in ['completed', 'cancelled']:
            return obj.deadline < timezone.now()
        return False
    
    def get_days_until_deadline(self, obj):
        if obj.deadline:
            delta = (obj.deadline.date() - timezone.now().date()).days
            return delta
        return None
    
    def get_progress_indicator(self, obj):
        """Calculate progress based on status and temporal data."""
        if obj.status == 'completed':
            return {'percentage': 100, 'status': 'done'}
        elif obj.status == 'cancelled':
            return {'percentage': 0, 'status': 'cancelled'}
        elif obj.status == 'backlog':
            return {'percentage': 0, 'status': 'not_started'}
        elif obj.started_at and obj.estimated_hours:
            elapsed = (timezone.now() - obj.started_at).total_seconds() / 3600
            pct = min(95, (elapsed / obj.estimated_hours) * 100)
            return {'percentage': round(pct, 1), 'status': 'in_progress'}
        return {'percentage': 5, 'status': 'started'}
    
    def get_subtask_count(self, obj):
        return obj.subtasks.count()
