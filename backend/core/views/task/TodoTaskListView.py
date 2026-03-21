from rest_framework import generics, status, filters
from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework.permissions import IsAuthenticated
from rest_framework.decorators import api_view, permission_classes
from django.db.models import Count, Q, Avg, F, Case, When, Value, IntegerField
from django.utils import timezone
from django.shortcuts import get_object_or_404
from datetime import timedelta

class TodoTaskListView(generics.ListAPIView):
    """List all tasks in TODO and BACKLOG status (ready to start)."""
    serializer_class = TaskListSerializer
    permission_classes = [IsAuthenticated]
    filter_backends = [filters.OrderingFilter, filters.SearchFilter]
    ordering_fields = ['deadline', 'priority', 'created_at', 'complexity_score']
    search_fields = ['title', 'description', 'task_code']
    
    def get_queryset(self):
        queryset = Task.objects.filter(
            status__in=[Task.Status.TODO, Task.Status.BACKLOG]
        ).select_related('assignee', 'creator')
        
        # Filter unassigned tasks
        unassigned_only = self.request.query_params.get('unassigned')
        if unassigned_only == 'true':
            queryset = queryset.filter(assignee__isnull=True)
        
        # Filter by priority
        priority = self.request.query_params.get('priority')
        if priority:
            queryset = queryset.filter(priority=priority)
        
        # Filter by skills match (if user has skills)
        skills_match = self.request.query_params.get('skills_match')
        if skills_match == 'true' and self.request.user.extracted_skills:
            user_skills = self.request.user.extracted_skills
            # Simple overlap check - can be enhanced with vector similarity
            queryset = queryset.filter(required_skills__overlap=user_skills)
        
        return queryset
    
    def list(self, request, *args, **kwargs):
        response = super().list(request, *args, **kwargs)
        queryset = self.get_queryset()
        
        metrics = {
            'total_backlog': queryset.filter(status=Task.Status.BACKLOG).count(),
            'total_todo': queryset.filter(status=Task.Status.TODO).count(),
            'unassigned_count': queryset.filter(assignee__isnull=True).count(),
            'urgent_count': queryset.filter(
                deadline__lte=timezone.now() + timedelta(days=3)
            ).count(),
            'by_complexity': queryset.values('complexity_score').annotate(
                count=Count('id')
            ).order_by('complexity_score')
        }
        response.data = {
            'tasks': response.data,
            'metrics': metrics
        }
        return response

