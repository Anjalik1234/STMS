from rest_framework import generics, status, filters
from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework.permissions import IsAuthenticated
from rest_framework.decorators import api_view, permission_classes
from django.db.models import Count, Q, Avg, F, Case, When, Value, IntegerField
from django.utils import timezone
from django.shortcuts import get_object_or_404
from datetime import timedelta


class MemberProgressComparisonView(APIView):
    """Compare progress across team members (manager view)."""
    permission_classes = [IsAuthenticated]
    
    def get(self, request):
        # Only managers and above can access
        if request.user.role not in [User.Role.MANAGER, User.Role.ADMIN, User.Role.TEAM_LEAD]:
            return Response(
                {"error": "Insufficient permissions"}, 
                status=status.HTTP_403_FORBIDDEN
            )
        
        department = request.query_params.get('department', request.user.department)
        
        members = User.objects.filter(
            department=department,
            assigned_tasks__isnull=False
        ).distinct().annotate(
            completed_this_month=Count(
                'assigned_tasks',
                filter=Q(
                    assigned_tasks__status=Task.Status.COMPLETED,
                    assigned_tasks__completed_date__month=timezone.now().month
                )
            ),
            in_progress=Count(
                'assigned_tasks',
                filter=Q(assigned_tasks__status=Task.Status.IN_PROGRESS)
            ),
            avg_quality=Avg(
                'assigned_tasks__quality_score',
                filter=Q(assigned_tasks__status=Task.Status.COMPLETED)
            ),
            total_completed=Count(
                'assigned_tasks',
                filter=Q(assigned_tasks__status=Task.Status.COMPLETED)
            )
        )
        
        comparison_data = []
        for member in members:
            completion_rate = (
                member.completed_this_month / (member.in_progress + member.completed_this_month) * 100
                if (member.in_progress + member.completed_this_month) > 0 else 0
            )
            
            comparison_data.append({
                'member_id': member.id,
                'name': member.get_full_name(),
                'role': member.role,
                'metrics': {
                    'completed_this_month': member.completed_this_month,
                    'in_progress': member.in_progress,
                    'total_completed': member.total_completed,
                    'avg_quality_score': round(member.avg_quality or 0, 2),
                    'completion_velocity': round(completion_rate, 1)
                }
            })
        
        # Sort by velocity
        comparison_data.sort(key=lambda x: x['metrics']['completion_velocity'], reverse=True)
        
        return Response({
            'department': department,
            'comparison_date': timezone.now().date(),
            'members': comparison_data,
            'team_average': {
                'avg_completion_velocity': sum(
                    m['metrics']['completion_velocity'] for m in comparison_data
                ) / len(comparison_data) if comparison_data else 0,
                'total_team_completed_this_month': sum(
                    m['metrics']['completed_this_month'] for m in comparison_data
                )
            }
        })