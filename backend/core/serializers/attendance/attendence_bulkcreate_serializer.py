from rest_framework import serializers
from django.utils import timezone
from datetime import timedelta
class AttendanceBulkCreateSerializer(serializers.Serializer):
    """
    Bulk create attendance records for multiple users in a meeting.
    """
    
    meeting_id = serializers.IntegerField()
    user_ids = serializers.ListField(
        child=serializers.IntegerField(),
        min_length=1
    )
    default_response_status = serializers.ChoiceField(
        choices=Attendance._meta.get_field('response_status').choices,
        default='pending'
    )
    
    def validate_meeting_id(self, value):
        try:
            Meeting.objects.get(id=value)
        except Meeting.DoesNotExist:
            raise serializers.ValidationError("Meeting does not exist.")
        return value
    
    def validate_user_ids(self, value):
        existing_users = User.objects.filter(id__in=value).values_list('id', flat=True)
        invalid_ids = set(value) - set(existing_users)
        if invalid_ids:
            raise serializers.ValidationError(f"Invalid user IDs: {invalid_ids}")
        return value