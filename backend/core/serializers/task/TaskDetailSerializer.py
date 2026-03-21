from rest_framework import serializers
from django.utils import timezone
from datetime import timedelta

class TaskDetailSerializer(serializers.ModelSerializer):
    """Full task serializer with all ML-relevant temporal data."""
    
    status_display = serializers.CharField(source='get_status_display', read_only=True)
    priority_display = serializers.CharField(source='get_priority_display', read_only=True)
    
    # Full nested objects
    assignee = UserDetailSerializer(read_only=True)
    creator = UserDetailSerializer(read_only=True)
    parent_task = TaskMinimalSerializer(read_only=True)
    subtasks = TaskMinimalSerializer(many=True, read_only=True)
    created_calendar = WorkCalendarSerializer(read_only=True)
    
    # Temporal analysis fields
    timeline_analysis = serializers.SerializerMethodField()
    delay_analysis = serializers.SerializerMethodField()
    productivity_context = serializers.SerializerMethodField()
    
    # ML feature aggregation
    ml_features = serializers.SerializerMethodField()
    
    class Meta:
        model = Task
        fields = [
            # Basic info
            'id', 'title', 'description', 'task_code',
            
            # Hierarchy
            'parent_task', 'subtasks',
            
            # People
            'creator', 'assignee',
            
            # Skills & complexity
            'required_skills', 'complexity_score', 'estimated_hours',
            
            # Status & priority
            'status', 'status_display', 'priority', 'priority_display',
            
            # Temporal tracking
            'created_at', 'updated_at', 'created_date', 'created_calendar',
            'planned_start_date', 'planned_end_date', 'deadline',
            'started_at', 'started_date', 'completed_at', 'completed_date',
            
            # Delay tracking
            'is_delayed', 'delay_hours', 'delay_reason',
            
            # Outcome metrics (ML labels)
            'actual_hours', 'quality_score', 'success_indicator',
            
            # Computed fields
            'timeline_analysis', 'delay_analysis', 'productivity_context', 'ml_features'
        ]
        read_only_fields = [
            'created_at', 'updated_at', 'created_date', 'started_date',
            'completed_date', 'is_delayed', 'delay_hours'
        ]
    
    def get_timeline_analysis(self, obj):
        """Analyze task timeline for ML features."""
        now = timezone.now()
        
        analysis = {
            'total_lifecycle_hours': None,
            'planning_lead_time_days': None,
            'execution_duration_hours': None,
            'deadline_pressure_score': None
        }
        
        # Total lifecycle
        if obj.created_at:
            end_time = obj.completed_at or now
            analysis['total_lifecycle_hours'] = round(
                (end_time - obj.created_at).total_seconds() / 3600, 2
            )
        
        # Planning lead time (creation to planned start)
        if obj.created_date and obj.planned_start_date:
            analysis['planning_lead_time_days'] = (
                obj.planned_start_date - obj.created_date
            ).days
        
        # Actual execution duration
        if obj.started_at:
            end_time = obj.completed_at or now
            analysis['execution_duration_hours'] = round(
                (end_time - obj.started_at).total_seconds() / 3600, 2
            )
        
        # Deadline pressure (0-1 scale, higher = more urgent)
        if obj.deadline and obj.created_at:
            total_time = (obj.deadline - obj.created_at).total_seconds()
            elapsed = (now - obj.created_at).total_seconds()
            if total_time > 0:
                analysis['deadline_pressure_score'] = round(
                    min(1.0, elapsed / total_time), 2
                )
        
        return analysis
    
    def get_delay_analysis(self, obj):
        """Analyze delays for ML classification features."""
        if not obj.is_delayed and not obj.completed_at:
            return {'status': 'on_track'}
        
        analysis = {
            'status': 'delayed' if obj.is_delayed else 'completed_with_delay',
            'delay_hours': obj.delay_hours,
            'delay_reason': obj.delay_reason,
            'estimated_vs_actual_ratio': None,
            'velocity_factor': None
        }
        
        if obj.estimated_hours and obj.actual_hours:
            ratio = obj.actual_hours / obj.estimated_hours
            analysis['estimated_vs_actual_ratio'] = round(ratio, 2)
            analysis['velocity_factor'] = round(1 / ratio, 2) if ratio > 0 else 0
        
        return analysis
    
    def get_productivity_context(self, obj):
        """Calendar context when task was created/executed."""
        if not obj.created_calendar:
            return None
        
        cal = obj.created_calendar
        return {
            'created_on': {
                'day_type': cal.day_type,
                'day_of_week': cal.day_of_week,
                'week_of_year': cal.week_of_year,
                'quarter': cal.quarter,
                'season': cal.season,
                'productivity_factor': cal.expected_productivity_factor,
                'is_period_end': cal.is_month_end or cal.is_quarter_end or cal.is_year_end
            }
        }
    
    def get_ml_features(self, obj):
        """Aggregate ML-ready feature vector."""
        return {
            # Categorical encodings
            'status_encoded': obj.status,
            'priority_numeric': obj.priority,
            'complexity_score': obj.complexity_score,
            
            # Temporal features
            'created_hour_of_day': obj.created_at.hour if obj.created_at else None,
            'created_day_of_week': obj.created_at.weekday() if obj.created_at else None,
            'deadline_day_of_week': obj.deadline.weekday() if obj.deadline else None,
            
            # Text features
            'title_length': len(obj.title),
            'description_length': len(obj.description),
            'skills_count': len(obj.required_skills) if obj.required_skills else 0,
            
            # Interaction features
            'complexity_priority_interaction': obj.complexity_score * obj.priority,
            
            # Target variables (for training)
            'target_actual_hours': obj.actual_hours,
            'target_quality_score': obj.quality_score,
            'target_success': obj.success_indicator,
            'target_is_delayed': obj.is_delayed
        }
