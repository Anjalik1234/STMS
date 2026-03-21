from rest_framework import serializers
from django.utils import timezone
from datetime import timedelta

class TaskMetricsSerializer(serializers.Serializer):
    """Serializer for ML model training data export."""
    
    # Task features
    task_id = serializers.IntegerField(source='id')
    complexity_score = serializers.FloatField()
    priority = serializers.IntegerField()
    estimated_hours = serializers.FloatField()
    required_skills_count = serializers.SerializerMethodField()
    
    # Temporal features
    created_day_of_week = serializers.IntegerField(source='created_at.weekday')
    created_hour = serializers.IntegerField(source='created_at.hour')
    deadline_day_of_week = serializers.IntegerField(source='deadline.weekday')
    planning_lead_days = serializers.SerializerMethodField()
    
    # Assignee features
    assignee_tenure_days = serializers.SerializerMethodField()
    assignee_skill_match_score = serializers.SerializerMethodField()
    
    # Calendar features
    created_productivity_factor = serializers.SerializerMethodField()
    
    # Target variables
    actual_hours = serializers.FloatField()
    is_delayed = serializers.BooleanField()
    quality_score = serializers.FloatField()
    success_indicator = serializers.BooleanField()
    
    def get_required_skills_count(self, obj):
        return len(obj.required_skills) if obj.required_skills else 0
    
    def get_planning_lead_days(self, obj):
        if obj.created_date and obj.planned_start_date:
            return (obj.planned_start_date - obj.created_date).days
        return 0
    
    def get_assignee_tenure_days(self, obj):
        if obj.assignee:
            return (timezone.now().date() - obj.assignee.date_joined).days
        return None
    
    def get_assignee_skill_match_score(self, obj):
        """Calculate Jaccard similarity between task skills and assignee skills."""
        if not obj.assignee or not obj.required_skills:
            return 0
        
        task_skills = set(obj.required_skills)
        user_skills = set(
            (obj.assignee.extracted_skills or []) + 
            (obj.assignee.declared_skills or [])
        )
        
        if not task_skills or not user_skills:
            return 0
        
        intersection = len(task_skills & user_skills)
        union = len(task_skills | user_skills)
        
        return round(intersection / union, 2) if union > 0 else 0
    
    def get_created_productivity_factor(self, obj):
        if obj.created_calendar:
            return obj.created_calendar.expected_productivity_factor
        return 1.0

