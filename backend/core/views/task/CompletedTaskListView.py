from rest_framework import generics, status, filters
from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework.permissions import IsAuthenticated
from rest_framework.decorators import api_view, permission_classes
from django.db.models import Count, Q, Avg, F, Case, When, Value, IntegerField
from django.utils import timezone
from django.shortcuts import get_object_or_404
from datetime import timedelta

class CompletedTaskListView(generics.ListAPIView):
    """List all completed tasks with outcome analysis."""
    serializer_class = TaskListSerializer
    permission_classes = [IsAuthenticated]
    filter_backends = [filters.OrderingFilter, filters.SearchFilter]
    ordering_fields = ['completed_at', 'deadline', 'actual_hours', 'quality_score']
    search_fields = ['title', 'task_code']
    
    def get_queryset(self):
        queryset = Task.objects.filter(
            status=Task.Status.COMPLETED
        ).select_related('assignee', 'creator')
        
        # Date range filtering
        date_from = self.request.query_params.get('from')
        date_to = self.request.query_params.get('to')
        
        if date_from:
            queryset = queryset.filter(completed_date__gte=date_from)
        if date_to:
            queryset = queryset.filter(completed_date__lte=date_to)
        
        # Filter by success indicator
        success = self.request.query_params.get('success')
        if success is not None:
            queryset = queryset.filter(success_indicator=success.lower() == 'true')
        
        return queryset
    
    def list(self, request, *args, **kwargs):
        response = super().list(request, *args, **kwargs)
        queryset = self.get_queryset()
        
        # Completion metrics
        total = queryset.count()
        metrics = {
            'total_completed': total,
            'on_time_rate': queryset.filter(is_delayed=False).count() / total * 100 if total else 0,
            'avg_quality_score': queryset.aggregate(avg=Avg('quality_score'))['avg'] or 0,
            'avg_actual_hours': queryset.aggregate(avg=Avg('actual_hours'))['avg'] or 0,
            'success_rate': queryset.filter(success_indicator=True).count() / total * 100 if total else 0,
            'completion_trend': queryset.values('completed_date').annotate(
                count=Count('id')
            ).order_by('completed_date')[:30]
        }
        response.data = {
            'tasks': response.data,
            'metrics': metrics
        }
        return response
