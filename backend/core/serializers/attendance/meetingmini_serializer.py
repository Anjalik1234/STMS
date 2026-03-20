from rest_framework import serializers
from django.utils import timezone
from datetime import timedelta
class MeetingMiniSerializer(serializers.ModelSerializer):
    """Minimal meeting info for attendance records."""
    
    class Meta:
        model = Meeting
        fields = ['id', 'title', 'meeting_type', 'scheduled_date', 'start_time', 'end_time']
