from rest_framework import generics, status, filters
from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework.permissions import IsAuthenticated
from rest_framework.decorators import api_view, permission_classes
from django.db.models import Count, Q, Avg, F, Case, When, Value, IntegerField
from django.utils import timezone
from django.shortcuts import get_object_or_404
from datetime import timedelta

from .models import Task, User
from .serializers import (
    TaskListSerializer, 
    TaskDetailSerializer,
    TaskMLFeatureSerializer
)


class InProgressTaskListView(generics.ListAPIView):
    """List all tasks currently in progress with workload metrics."""
    serializer_class = TaskListSerializer
    permission_classes = [IsAuthenticated]
    filter_backends = [filters.OrderingFilter, filters.SearchFilter]
    ordering_fields = ['deadline', 'priority', 'started_at', 'complexity_score']
    search_fields = ['title', 'description', 'task_code']
    
    def get_queryset(self):
        queryset = Task.objects.filter(
            status=Task.Status.IN_PROGRESS
        ).select_related('assignee', 'creator').prefetch_related('subtasks')
        
        # Filter by assignee if provided
        assignee_id = self.request.query_params.get('assignee')
        if assignee_id:
            queryset = queryset.filter(assignee_id=assignee_id)
        
        # Filter by department through assignee
        department = self.request.query_params.get('department')
        if department:
            queryset = queryset.filter(assignee__department=department)
        
        return queryset
    
    def list(self, request, *args, **kwargs):
        response = super().list(request, *args, **kwargs)
        
        # Add aggregate metrics
        queryset = self.get_queryset()
        metrics = {
            'total_count': queryset.count(),
            'total_estimated_hours': queryset.aggregate(
                total=Avg('estimated_hours')
            )['total'] or 0,
            'avg_complexity': queryset.aggregate(
                avg=Avg('complexity_score')
            )['avg'] or 0,
            'overdue_count': queryset.filter(deadline__lt=timezone.now()).count(),
            'by_priority': queryset.values('priority').annotate(
                count=Count('id')
            ).order_by('priority')
        }
        response.data = {
            'tasks': response.data,
            'metrics': metrics
        }
        return response