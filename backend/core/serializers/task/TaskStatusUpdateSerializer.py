from rest_framework import serializers
from django.utils import timezone
from datetime import timedelta

class TaskStatusUpdateSerializer(serializers.ModelSerializer):
    """Dedicated serializer for status transitions with required fields."""
    
    delay_reason = serializers.CharField(required=False, allow_blank=True)
    actual_hours = serializers.FloatField(required=False, allow_null=True)
    quality_score = serializers.FloatField(
        required=False, 
        allow_null=True,
        min_value=0,
        max_value=10
    )
    
    class Meta:
        model = Task
        fields = ['status', 'delay_reason', 'actual_hours', 'quality_score']
    
    def validate(self, data):
        status = data.get('status')
        
        # Require delay reason when marking delayed/blocked
        if status in ['blocked'] and not data.get('delay_reason'):
            if not self.instance.delay_reason:
                raise serializers.ValidationError({
                    'delay_reason': 'Required when marking task as blocked.'
                })
        
        # Require actual hours and quality score on completion
        if status == 'completed':
            if data.get('actual_hours') is None and self.instance.actual_hours is None:
                raise serializers.ValidationError({
                    'actual_hours': 'Required when completing task.'
                })
        
        return data

