from rest_framework import viewsets, status, filters
from rest_framework.decorators import action
from rest_framework.response import Response
from rest_framework.permissions import IsAuthenticated
from django.db.models import Count, Avg, Q, F, Case, When, Value, IntegerField
from django.utils import timezone
from datetime import timedelta

from .models import Attendance, Meeting, User
from .serializers import (
    AttendanceSerializer,
    AttendanceCreateSerializer,
    AttendanceUpdateSerializer,
    AttendanceBulkCreateSerializer,
    AttendanceStatsSerializer,
    MeetingWithAttendanceSerializer,
)


class IsAdminOrManagerOrReadOnly(IsAuthenticated):
    """Allow read access to all authenticated, write only to admin/manager."""
    
    def has_permission(self, request, view):
        if not super().has_permission(request, view):
            return False
        
        if request.method in ['GET', 'HEAD', 'OPTIONS']:
            return True
        
        return request.user.role in ['admin', 'manager', 'team_lead']