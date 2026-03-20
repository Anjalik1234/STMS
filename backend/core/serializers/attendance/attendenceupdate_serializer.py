from rest_framework import serializers
from django.utils import timezone
from datetime import timedelta
class AttendanceUpdateSerializer(serializers.ModelSerializer):
    """
    Serializer for updating attendance status and metrics.
    Use for PATCH/PUT requests.
    """
    
    class Meta:
        model = Attendance
        fields = [
            'response_status',
            'attended',
            'joined_at',
            'left_at',
            'participation_score',
            'spoke_count',
            'chat_messages_count',
            'screen_share_minutes',
            'contributions_summary',
        ]
    
    def validate_participation_score(self, value):
        if value is not None and (value < 0 or value > 10):
            raise serializers.ValidationError("Participation score must be between 0 and 10.")
        return value
    
    def update(self, instance, validated_data):
        # Auto-calculate attendance_duration_minutes if times provided
        joined_at = validated_data.get('joined_at', instance.joined_at)
        left_at = validated_data.get('left_at', instance.left_at)
        
        if joined_at and left_at:
            duration = left_at - joined_at
            validated_data['attendance_duration_minutes'] = int(duration.total_seconds() / 60)
        
        return super().update(instance, validated_data)