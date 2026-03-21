from rest_framework import generics, status, filters
from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework.permissions import IsAuthenticated
from rest_framework.decorators import api_view, permission_classes
from django.db.models import Count, Q, Avg, F, Case, When, Value, IntegerField
from django.utils import timezone
from django.shortcuts import get_object_or_404
from datetime import timedelta


class AssignedMembersListView(APIView):
    """List all members who have assigned tasks with workload overview."""
    permission_classes = [IsAuthenticated]
    
    def get(self, request):
        # Get all users with at least one task assignment
        members = User.objects.filter(
            assigned_tasks__isnull=False
        ).distinct().annotate(
            total_assigned=Count('assigned_tasks'),
            in_progress_count=Count(
                'assigned_tasks',
                filter=Q(assigned_tasks__status=Task.Status.IN_PROGRESS)
            ),
            completed_count=Count(
                'assigned_tasks',
                filter=Q(assigned_tasks__status=Task.Status.COMPLETED)
            ),
            todo_count=Count(
                'assigned_tasks',
                filter=Q(assigned_tasks__status__in=[
                    Task.Status.TODO, Task.Status.BACKLOG
                ])
            ),
            overdue_count=Count(
                'assigned_tasks',
                filter=Q(
                    assigned_tasks__deadline__lt=timezone.now(),
                    assigned_tasks__status__in=[
                        Task.Status.TODO, 
                        Task.Status.IN_PROGRESS, 
                        Task.Status.BACKLOG
                    ]
                )
            ),
            avg_complexity=Avg('assigned_tasks__complexity_score'),
            total_estimated_hours=Sum(
                'assigned_tasks__estimated_hours',
                filter=Q(assigned_tasks__status=Task.Status.IN_PROGRESS)
            )
        ).order_by('-in_progress_count')
        
        # Department filter
        department = request.query_params.get('department')
        if department:
            members = members.filter(department=department)
        
        # Role filter
        role = request.query_params.get('role')
        if role:
            members = members.filter(role=role)
        
        data = []
        for member in members:
            data.append({
                'id': member.id,
                'employee_id': member.employee_id,
                'name': member.get_full_name(),
                'email': member.email,
                'department': member.department,
                'role': member.role,
                'workload': {
                    'total_assigned': member.total_assigned,
                    'in_progress': member.in_progress_count,
                    'completed': member.completed_count,
                    'todo': member.todo_count,
                    'overdue': member.overdue_count
                },
                'capacity_metrics': {
                    'avg_task_complexity': round(member.avg_complexity or 0, 2),
                    'current_estimated_hours': member.total_estimated_hours or 0,
                    'utilization_rate': self._calculate_utilization(member)
                },
                'skills': member.extracted_skills or member.declared_skills or []
            })
        
        # Add summary statistics
        summary = {
            'total_members': len(data),
            'total_in_progress_tasks': sum(m['workload']['in_progress'] for m in data),
            'avg_utilization': sum(m['capacity_metrics']['utilization_rate'] for m in data) / len(data) if data else 0,
            'members_with_overdue': sum(1 for m in data if m['workload']['overdue'] > 0)
        }
        
        return Response({
            'members': data,
            'summary': summary
        })
    
    def _calculate_utilization(self, member):
        """Calculate utilization rate based on in-progress work."""
        # Assume 40 hours/week standard capacity
        standard_weekly_hours = 40
        current_hours = member.total_estimated_hours or 0
        
        if current_hours == 0:
            return 0
        return min(round((current_hours / standard_weekly_hours) * 100, 1), 150)  # Cap at 150%