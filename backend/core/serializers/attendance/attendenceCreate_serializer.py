from rest_framework import serializers
from django.utils import timezone
from datetime import timedelta
class AttendanceCreateSerializer(serializers.ModelSerializer):
    """
    Simplified serializer for creating attendance records.
    Use for POST requests.
    """
    
    class Meta:
        model = Attendance
        fields = [
            'meeting',
            'user',
            'response_status',
        ]
    
    def validate(self, data):
        # Ensure meeting and user combination is unique
        if Attendance.objects.filter(
            meeting=data['meeting'],
            user=data['user']
        ).exists():
            raise serializers.ValidationError(
                "Attendance record already exists for this user and meeting."
            )
        return data