from rest_framework import generics, status, filters
from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework.permissions import IsAuthenticated
from rest_framework.decorators import api_view, permission_classes
from django.db.models import Count, Q, Avg, F, Case, When, Value, IntegerField
from django.utils import timezone
from django.shortcuts import get_object_or_404
from datetime import timedelta


class MemberTaskDetailView(APIView):
    """Detailed task breakdown for a specific member."""
    permission_classes = [IsAuthenticated]
    
    def get(self, request, member_id):
        member = get_object_or_404(User, id=member_id)
        
        # Get all tasks for this member
        tasks = Task.objects.filter(assignee=member).select_related('parent_task')
        
        # Categorize tasks
        in_progress = tasks.filter(status=Task.Status.IN_PROGRESS)
        completed = tasks.filter(status=Task.Status.COMPLETED)
        todo = tasks.filter(status__in=[Task.Status.TODO, Task.Status.BACKLOG])
        
        response_data = {
            'member': {
                'id': member.id,
                'name': member.get_full_name(),
                'department': member.department,
                'role': member.role,
                'date_joined': member.date_joined,
                'skills': member.extracted_skills or member.declared_skills or []
            },
            'current_workload': {
                'in_progress_tasks': TaskListSerializer(in_progress, many=True).data,
                'in_progress_count': in_progress.count(),
                'in_progress_hours': in_progress.aggregate(
                    total=Sum('estimated_hours')
                )['total'] or 0,
                'avg_complexity_current': in_progress.aggregate(
                    avg=Avg('complexity_score')
                )['avg'] or 0
            },
            'completed_summary': {
                'recent_completed': TaskListSerializer(
                    completed.order_by('-completed_at')[:10], 
                    many=True
                ).data,
                'total_completed': completed.count(),
                'this_month': completed.filter(
                    completed_date__month=timezone.now().month,
                    completed_date__year=timezone.now().year
                ).count(),
                'avg_quality': completed.aggregate(avg=Avg('quality_score'))['avg'] or 0,
                'on_time_rate': (
                    completed.filter(is_delayed=False).count() / completed.count() * 100
                    if completed.count() > 0 else 0
                )
            },
            'upcoming_work': {
                'todo_tasks': TaskListSerializer(todo.order_by('deadline'), many=True).data,
                'todo_count': todo.count(),
                'urgent_deadlines': todo.filter(
                    deadline__lte=timezone.now() + timedelta(days=3)
                ).count()
            },
            'performance_trends': self._get_performance_trends(member)
        }
        
        return Response(response_data)
    
    def _get_performance_trends(self, member):
        """Calculate performance trends over time."""
        completed = Task.objects.filter(
            assignee=member,
            status=Task.Status.COMPLETED,
            completed_at__isnull=False
        )
        
        # Last 6 months completion data
        months_data = []
        for i in range(5, -1, -1):
            month_start = timezone.now().replace(day=1) - timedelta(days=i*30)
            month_end = (month_start + timedelta(days=32)).replace(day=1)
            
            month_tasks = completed.filter(
                completed_at__gte=month_start,
                completed_at__lt=month_end
            )
            
            months_data.append({
                'month': month_start.strftime('%Y-%m'),
                'completed_count': month_tasks.count(),
                'avg_quality': month_tasks.aggregate(avg=Avg('quality_score'))['avg'] or 0,
                'avg_hours': month_tasks.aggregate(avg=Avg('actual_hours'))['avg'] or 0
            })
        
        return months_data
