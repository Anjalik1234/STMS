from rest_framework import serializers
from django.utils import timezone
from datetime import timedelta

class TaskMinimalSerializer(serializers.ModelSerializer):
    """Minimal task info for nesting in other serializers."""
    
    status_display = serializers.CharField(source='get_status_display', read_only=True)
    priority_display = serializers.CharField(source='get_priority_display', read_only=True)
    
    class Meta:
        model = Task
        fields = ['id', 'title', 'task_code', 'status', 'status_display', 
                  'priority', 'priority_display', 'deadline']
