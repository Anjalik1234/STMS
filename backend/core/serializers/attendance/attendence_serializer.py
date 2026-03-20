from rest_framework import serializers
from django.utils import timezone
from datetime import timedelta
class AttendanceSerializer(serializers.ModelSerializer):
    """
    Full Attendance serializer with nested read-only data.
    Use for GET requests and detailed views.
    """
    
    user = UserMiniSerializer(read_only=True)
    meeting = MeetingMiniSerializer(read_only=True)
    user_id = serializers.PrimaryKeyRelatedField(
        queryset=User.objects.all(),
        source='user',
        write_only=True
    )
    meeting_id = serializers.PrimaryKeyRelatedField(
        queryset=Meeting.objects.all(),
        source='meeting',
        write_only=True
    )
    
    # Computed fields
    attendance_percentage = serializers.SerializerMethodField()
    is_late = serializers.SerializerMethodField()
    is_early_departure = serializers.SerializerMethodField()
    
    class Meta:
        model = Attendance
        fields = [
            'id',
            'meeting',
            'meeting_id',
            'user',
            'user_id',
            'response_status',
            'attended',
            'joined_at',
            'left_at',
            'attendance_duration_minutes',
            'participation_score',
            'spoke_count',
            'chat_messages_count',
            'screen_share_minutes',
            'contributions_summary',
            # Computed fields
            'attendance_percentage',
            'is_late',
            'is_early_departure',
        ]
        read_only_fields = ['attendance_duration_minutes']
    
    def get_attendance_percentage(self, obj: Attendance) -> float:
        """Calculate what percentage of the meeting the user attended."""
        if not obj.meeting or not obj.meeting.duration_minutes or not obj.attendance_duration_minutes:
            return 0.0
        percentage = (obj.attendance_duration_minutes / obj.meeting.duration_minutes) * 100
        return round(min(percentage, 100), 2)
    
    def get_is_late(self, obj: Attendance) -> bool:
        """Check if user joined more than 5 minutes after meeting start."""
        if not obj.joined_at or not obj.meeting or not obj.meeting.start_time:
            return False
        grace_period = timedelta(minutes=5)
        return obj.joined_at > (obj.meeting.start_time + grace_period)
    
    def get_is_early_departure(self, obj: Attendance) -> bool:
        """Check if user left more than 5 minutes before meeting end."""
        if not obj.left_at or not obj.meeting or not obj.meeting.end_time:
            return False
        grace_period = timedelta(minutes=5)
        return obj.left_at < (obj.meeting.end_time - grace_period)