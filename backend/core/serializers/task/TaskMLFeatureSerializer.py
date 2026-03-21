from rest_framework import serializers
from django.utils import timezone
from datetime import timedelta


class TaskMLFeatureSerializer(serializers.ModelSerializer):
    """
    Optimized serializer for ML pipeline consumption.
    Flattens related data and includes all predictive features.
    """
    
    # Flattened assignee features
    assignee_tenure_days = serializers.SerializerMethodField()
    assignee_skill_match = serializers.SerializerMethodField()
    assignee_department = serializers.CharField(source='assignee.department', read_only=True)
    assignee_role = serializers.CharField(source='assignee.role', read_only=True)
    
    # Calendar features at creation
    created_day_of_week = serializers.IntegerField(source='created_calendar.day_of_week', read_only=True)
    created_month = serializers.IntegerField(source='created_calendar.month', read_only=True)
    created_quarter = serializers.IntegerField(source='created_calendar.quarter', read_only=True)
    created_productivity_factor = serializers.FloatField(
        source='created_calendar.expected_productivity_factor', 
        read_only=True
    )
    
    # Computed features
    description_length = serializers.SerializerMethodField()
    skill_count = serializers.SerializerMethodField()
    has_subtasks = serializers.SerializerMethodField()
    days_from_creation_to_start = serializers.SerializerMethodField()
    
    class Meta:
        model = Task
        fields = [
            # Identifiers
            'id', 'task_code',
            
            # Target variables (labels)
            'actual_hours', 'quality_score', 'success_indicator', 
            'is_delayed', 'delay_hours',
            
            # Numerical features
            'complexity_score', 'estimated_hours', 'priority',
            'description_length', 'skill_count',
            
            # Categorical features
            'status', 'required_skills', 'assignee_department', 'assignee_role',
            
            # Temporal features
            'created_at', 'created_date', 'created_day_of_week', 
            'created_month', 'created_quarter', 'created_productivity_factor',
            'planned_start_date', 'planned_end_date', 'deadline',
            'started_at', 'completed_at',
            'days_from_creation_to_start',
            
            # Hierarchy features
            'parent_task', 'has_subtasks',
            
            # Assignee features
            'assignee_tenure_days', 'assignee_skill_match',
        ]
    
    def get_assignee_tenure_days(self, obj):
        if obj.assignee and obj.assignee.date_joined:
            return (obj.created_at.date() - obj.assignee.date_joined).days
        return None
    
    def get_assignee_skill_match(self, obj):
        """Calculate skill overlap between task requirements and assignee skills."""
        if not obj.assignee or not obj.required_skills:
            return 0.0
        
        assignee_skills = set(
            (obj.assignee.extracted_skills or []) + 
            (obj.assignee.declared_skills or [])
        )
        if not assignee_skills:
            return 0.0
        
        required = set(obj.required_skills)
        if not required:
            return 1.0  # No requirements = perfect match
        
        intersection = len(required & assignee_skills)
        return intersection / len(required)
    
    def get_description_length(self, obj):
        return len(obj.description) if obj.description else 0
    
    def get_skill_count(self, obj):
        return len(obj.required_skills) if obj.required_skills else 0
    
    def get_has_subtasks(self, obj):
        return obj.subtasks.exists()
    
    def get_days_from_creation_to_start(self, obj):
        if obj.created_at and obj.started_at:
            return (obj.started_at.date() - obj.created_at.date()).days
        return None
