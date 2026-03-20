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
class AttendanceViewSet(viewsets.ModelViewSet):
    """
    ViewSet for Attendance management.
    
    Provides CRUD operations plus custom actions for:
    - Bulk creation
    - User statistics
    - Meeting attendance reports
    - Check-in/Check-out
    """
    
    queryset = Attendance.objects.select_related('user', 'meeting', 'meeting__organizer')
    serializer_class = AttendanceSerializer
    permission_classes = [IsAdminOrManagerOrReadOnly]
    filter_backends = [filters.OrderingFilter, filters.SearchFilter]
    ordering_fields = ['joined_at', 'participation_score', 'created_at']
    search_fields = ['user__first_name', 'user__last_name', 'user__email']
    
    def get_serializer_class(self):
        if self.action == 'create':
            return AttendanceCreateSerializer
        elif self.action in ['update', 'partial_update']:
            return AttendanceUpdateSerializer
        elif self.action == 'bulk_create':
            return AttendanceBulkCreateSerializer
        elif self.action == 'user_stats':
            return AttendanceStatsSerializer
        return self.serializer_class
    
    def get_queryset(self):
        """
        Filter queryset based on user role and query parameters.
        """
        queryset = super().get_queryset()
        user = self.request.user
        
        # Non-admin users can only see their own attendance unless specified
        if user.role not in ['admin', 'manager', 'team_lead']:
            queryset = queryset.filter(user=user)
        
        # Filter by query params
        meeting_id = self.request.query_params.get('meeting_id')
        if meeting_id:
            queryset = queryset.filter(meeting_id=meeting_id)
        
        user_id = self.request.query_params.get('user_id')
        if user_id and user.role in ['admin', 'manager', 'team_lead']:
            queryset = queryset.filter(user_id=user_id)
        
        date_from = self.request.query_params.get('date_from')
        date_to = self.request.query_params.get('date_to')
        if date_from:
            queryset = queryset.filter(meeting__scheduled_date__gte=date_from)
        if date_to:
            queryset = queryset.filter(meeting__scheduled_date__lte=date_to)
        
        response_status = self.request.query_params.get('response_status')
        if response_status:
            queryset = queryset.filter(response_status=response_status)
        
        attended = self.request.query_params.get('attended')
        if attended is not None:
            queryset = queryset.filter(attended=attended.lower() == 'true')
        
        return queryset
    
    @action(detail=True, methods=['post'])
    def check_in(self, request, pk=None):
        """
        Record user check-in to a meeting.
        Sets attended=True and joined_at to current time.
        """
        attendance = self.get_object()
        
        # Permission check: user can only check themselves in
        if request.user != attendance.user and request.user.role not in ['admin', 'manager']:
            return Response(
                {'error': 'Can only check in yourself.'},
                status=status.HTTP_403_FORBIDDEN
            )
        
        if attendance.attended and attendance.joined_at:
            return Response(
                {'error': 'Already checked in.'},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        attendance.attended = True
        attendance.joined_at = timezone.now()
        attendance.save()
        
        serializer = self.get_serializer(attendance)
        return Response(serializer.data)
    
    @action(detail=True, methods=['post'])
    def check_out(self, request, pk=None):
        """
        Record user check-out from a meeting.
        Sets left_at and calculates duration.
        """
        attendance = self.get_object()
        
        if request.user != attendance.user and request.user.role not in ['admin', 'manager']:
            return Response(
                {'error': 'Can only check out yourself.'},
                status=status.HTTP_403_FORBIDDEN
            )
        
        if not attendance.attended or not attendance.joined_at:
            return Response(
                {'error': 'Must check in before checking out.'},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        if attendance.left_at:
            return Response(
                {'error': 'Already checked out.'},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        attendance.left_at = timezone.now()
        duration = attendance.left_at - attendance.joined_at
        attendance.attendance_duration_minutes = int(duration.total_seconds() / 60)
        attendance.save()
        
        serializer = self.get_serializer(attendance)
        return Response(serializer.data)
    
    @action(detail=True, methods=['post'])
    def respond(self, request, pk=None):
        """
        Update response status (accept/decline/tentative).
        """
        attendance = self.get_object()
        response_status = request.data.get('response_status')
        
        valid_statuses = ['accepted', 'declined', 'tentative']
        if response_status not in valid_statuses:
            return Response(
                {'error': f'Invalid status. Choose from: {valid_statuses}'},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        # Users can only update their own response
        if request.user != attendance.user and request.user.role not in ['admin', 'manager']:
            return Response(
                {'error': 'Can only update your own response.'},
                status=status.HTTP_403_FORBIDDEN
            )
        
        attendance.response_status = response_status
        attendance.save()
        
        serializer = self.get_serializer(attendance)
        return Response(serializer.data)
    
    @action(detail=False, methods=['post'])
    def bulk_create(self, request):
        """
        Bulk create attendance records for multiple users in a meeting.
        Only accessible by organizers, admins, or managers.
        """
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        
        meeting_id = serializer.validated_data['meeting_id']
        user_ids = serializer.validated_data['user_ids']
        default_status = serializer.validated_data['default_response_status']
        
        meeting = Meeting.objects.get(id=meeting_id)
        
        # Permission check
        if request.user != meeting.organizer and request.user.role not in ['admin', 'manager']:
            return Response(
                {'error': 'Only meeting organizer or managers can bulk add attendees.'},
                status=status.HTTP_403_FORBIDDEN
            )
        
        created = []
        skipped = []
        
        for user_id in user_ids:
            if Attendance.objects.filter(meeting=meeting, user_id=user_id).exists():
                skipped.append(user_id)
                continue
            
            attendance = Attendance.objects.create(
                meeting=meeting,
                user_id=user_id,
                response_status=default_status
            )
            created.append(attendance.id)
        
        return Response({
            'created_count': len(created),
            'created_ids': created,
            'skipped_count': len(skipped),
            'skipped_user_ids': skipped,
        }, status=status.HTTP_201_CREATED)
    
    @action(detail=False, methods=['get'])
    def my_attendance(self, request):
        """
        Get current user's attendance records.
        """
        queryset = self.get_queryset().filter(user=request.user)
        
        # Additional filters
        upcoming = request.query_params.get('upcoming')
        if upcoming == 'true':
            queryset = queryset.filter(
                meeting__scheduled_date__gte=timezone.now().date()
            )
        
        past = request.query_params.get('past')
        if past == 'true':
            queryset = queryset.filter(
                meeting__scheduled_date__lt=timezone.now().date()
            )
        
        page = self.paginate_queryset(queryset)
        if page is not None:
            serializer = self.get_serializer(page, many=True)
            return self.get_paginated_response(serializer.data)
        
        serializer = self.get_serializer(queryset, many=True)
        return Response(serializer.data)
    
    @action(detail=False, methods=['get'], permission_classes=[IsAdminOrManagerOrReadOnly])
    def user_stats(self, request):
        """
        Get attendance statistics for a specific user or all users.
        """
        user_id = request.query_params.get('user_id')
        date_from = request.query_params.get('date_from')
        date_to = request.query_params.get('date_to')
        
        # Base queryset
        queryset = Attendance.objects.select_related('user', 'meeting')
        
        if user_id:
            queryset = queryset.filter(user_id=user_id)
        
        if date_from:
            queryset = queryset.filter(meeting__scheduled_date__gte=date_from)
        if date_to:
            queryset = queryset.filter(meeting__scheduled_date__lte=date_to)
        
        # Aggregate statistics per user
        stats = queryset.values('user').annotate(
            total_meetings=Count('id'),
            attended_count=Count(Case(When(attended=True, then=1), output_field=IntegerField())),
            avg_participation_score=Avg('participation_score'),
            total_chat_messages=Sum('chat_messages_count'),
            late_joins=Count(Case(
                When(joined_at__gt=F('meeting__start_time') + timedelta(minutes=5), then=1),
                output_field=IntegerField()
            )),
            early_departures=Count(Case(
                When(left_at__lt=F('meeting__end_time') - timedelta(minutes=5), then=1),
                output_field=IntegerField()
            ))
        ).order_by('-total_meetings')
        
        # Calculate attendance rate
        for stat in stats:
            stat['attendance_rate'] = round(
                (stat['attended_count'] / stat['total_meetings'] * 100), 2
            ) if stat['total_meetings'] > 0 else 0
        
        # Serialize with user details
        result = []
        for stat in stats:
            user = User.objects.get(id=stat['user'])
            stat['user'] = user
            result.append(AttendanceStatsSerializer(stat).data)
        
        return Response(result)
    
    @action(detail=False, methods=['get'], permission_classes=[IsAdminOrManagerOrReadOnly])
    def meeting_report(self, request):
        """
        Get comprehensive attendance report for a specific meeting.
        """
        meeting_id = request.query_params.get('meeting_id')
        if not meeting_id:
            return Response(
                {'error': 'meeting_id parameter required.'},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        try:
            meeting = Meeting.objects.prefetch_related(
                'attendances',
                'attendances__user'
            ).get(id=meeting_id)
        except Meeting.DoesNotExist:
            return Response(
                {'error': 'Meeting not found.'},
                status=status.HTTP_404_NOT_FOUND
            )
        
        serializer = MeetingWithAttendanceSerializer(meeting)
        return Response(serializer.data)


# URL Router Configuration
# urls.py

from django.urls import path, include
from rest_framework.routers import DefaultRouter

router = DefaultRouter()
router.register(r'attendance', AttendanceViewSet, basename='attendance')

urlpatterns = [
    path('', include(router.urls)),
]