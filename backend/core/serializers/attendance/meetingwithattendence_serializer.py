from rest_framework import serializers
from django.utils import timezone
from datetime import timedelta
class MeetingWithAttendanceSerializer(serializers.ModelSerializer):
    """
    Meeting detail view with all attendance records.
    """
    
    organizer = UserMiniSerializer(read_only=True)
    attendances = AttendanceSerializer(many=True, read_only=True)
    attendance_summary = serializers.SerializerMethodField()
    
    class Meta:
        model = Meeting
        fields = [
            'id',
            'title',
            'meeting_type',
            'organizer',
            'scheduled_date',
            'start_time',
            'end_time',
            'duration_minutes',
            'attendances',
            'attendance_summary',
        ]
    
    def get_attendance_summary(self, obj: Meeting) -> dict:
        attendances = obj.attendances.all()
        total = attendances.count()
        if total == 0:
            return {
                'total_invited': 0,
                'accepted': 0,
                'declined': 0,
                'attended': 0,
                'attendance_rate': 0,
            }
        
        return {
            'total_invited': total,
            'accepted': attendances.filter(response_status='accepted').count(),
            'declined': attendances.filter(response_status='declined').count(),
            'attended': attendances.filter(attended=True).count(),
            'attendance_rate': round(
                (attendances.filter(attended=True).count() / total) * 100, 2
            ),
        }