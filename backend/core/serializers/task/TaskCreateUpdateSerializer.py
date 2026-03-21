from rest_framework import serializers
from django.utils import timezone
from datetime import timedelta

class TaskCreateUpdateSerializer(serializers.ModelSerializer):
    """Serializer for creating and updating tasks with business logic."""
    
    # Allow setting assignee by ID
    assignee_id = serializers.PrimaryKeyRelatedField(
        source='assignee',
        queryset=User.objects.all(),
        required=False,
        allow_null=True
    )
    parent_task_id = serializers.PrimaryKeyRelatedField(
        source='parent_task',
        queryset=Task.objects.all(),
        required=False,
        allow_null=True
    )
    created_calendar_id = serializers.PrimaryKeyRelatedField(
        source='created_calendar',
        queryset=WorkCalendar.objects.all(),
        required=False,
        allow_null=True
    )
    
    class Meta:
        model = Task
        fields = [
            'title', 'description', 'task_code',
            'parent_task_id', 'assignee_id', 'created_calendar_id',
            'required_skills', 'complexity_score', 'estimated_hours',
            'planned_start_date', 'planned_end_date', 'deadline',
            'status', 'priority'
        ]
    
    def validate_task_code(self, value):
        """Ensure task code follows organization pattern."""
        if not value or len(value) < 3:
            raise serializers.ValidationError("Task code must be at least 3 characters.")
        return value.upper()
    
    def validate(self, data):
        """Cross-field validation for temporal consistency."""
        errors = {}
        
        # Date consistency
        if data.get('planned_start_date') and data.get('planned_end_date'):
            if data['planned_start_date'] > data['planned_end_date']:
                errors['planned_end_date'] = "End date must be after start date."
        
        if data.get('planned_end_date') and data.get('deadline'):
            if data['planned_end_date'] > data['deadline'].date():
                errors['deadline'] = "Deadline must be after planned end date."
        
        # Hierarchy validation
        parent = data.get('parent_task')
        if parent and self.instance and parent == self.instance:
            errors['parent_task_id'] = "Task cannot be its own parent."
        
        # Status transition validation
        if self.instance and 'status' in data:
            valid_transitions = self._get_valid_transitions(self.instance.status)
            if data['status'] not in valid_transitions:
                errors['status'] = f"Invalid transition from {self.instance.status} to {data['status']}"
        
        if errors:
            raise serializers.ValidationError(errors)
        
        return data
    
    def _get_valid_transitions(self, current_status):
        """Define valid workflow transitions."""
        transitions = {
            'backlog': ['todo', 'cancelled'],
            'todo': ['in_progress', 'backlog', 'cancelled'],
            'in_progress': ['in_review', 'blocked', 'cancelled'],
            'in_review': ['completed', 'in_progress', 'cancelled'],
            'blocked': ['in_progress', 'cancelled'],
            'completed': [],  # Terminal state
            'cancelled': ['backlog']  # Can reopen
        }
        return transitions.get(current_status, [])
    
    def create(self, validated_data):
        # Set creator from request context
        validated_data['creator'] = self.context['request'].user
        
        # Auto-set created_calendar if not provided
        if not validated_data.get('created_calendar'):
            today = timezone.now().date()
            try:
                validated_data['created_calendar'] = WorkCalendar.objects.get(date=today)
            except WorkCalendar.DoesNotExist:
                pass
        
        return super().create(validated_data)
    
    def update(self, instance, validated_data):
        # Track status changes for temporal fields
        new_status = validated_data.get('status')
        if new_status and new_status != instance.status:
            now = timezone.now()
            if new_status == 'in_progress' and not instance.started_at:
                validated_data['started_at'] = now
                validated_data['started_date'] = now.date()
            elif new_status == 'completed' and not instance.completed_at:
                validated_data['completed_at'] = now
                validated_data['completed_date'] = now.date()
                
                # Calculate delay
                if instance.deadline and now > instance.deadline:
                    validated_data['is_delayed'] = True
                    validated_data['delay_hours'] = round(
                        (now - instance.deadline).total_seconds() / 3600, 2
                    )
        
        return super().update(instance, validated_data)

