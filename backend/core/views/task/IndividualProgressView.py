from rest_framework import generics, status, filters
from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework.permissions import IsAuthenticated
from rest_framework.decorators import api_view, permission_classes
from django.db.models import Count, Q, Avg, F, Case, When, Value, IntegerField
from django.utils import timezone
from django.shortcuts import get_object_or_404
from datetime import timedelta


class IndividualProgressView(APIView):
    """Comprehensive progress view for the authenticated user."""
    permission_classes = [IsAuthenticated]
    
    def get(self, request):
        user = request.user
        
        # Base querysets
        all_tasks = Task.objects.filter(assignee=user)
        in_progress = all_tasks.filter(status=Task.Status.IN_PROGRESS)
        completed = all_tasks.filter(status=Task.Status.COMPLETED)
        
        # Calculate completion rate over time
        completion_stats = self._calculate_completion_stats(completed)
        
        # Current sprint/week progress
        current_progress = self._calculate_current_progress(in_progress)
        
        response_data = {
            'user': {
                'id': user.id,
                'name': user.get_full_name(),
                'department': user.department
            },
            'task_summary': {
                'total_assigned': all_tasks.count(),
                'in_progress': {
                    'count': in_progress.count(),
                    'tasks': TaskListSerializer(in_progress.order_by('deadline'), many=True).data,
                    'total_estimated_hours': in_progress.aggregate(
                        total=Sum('estimated_hours')
                    )['total'] or 0,
                    'nearest_deadline': in_progress.order_by('deadline').values_list(
                        'deadline', flat=True
                    ).first()
                },
                'completed': {
                    'count': completed.count(),
                    'this_week': completed.filter(
                        completed_at__gte=timezone.now() - timedelta(days=7)
                    ).count(),
                    'this_month': completed.filter(
                        completed_date__month=timezone.now().month
                    ).count(),
                    'total_actual_hours': completed.aggregate(
                        total=Sum('actual_hours')
                    )['total'] or 0
                }
            },
            'performance_metrics': {
                'completion_rate': completion_stats['rate'],
                'avg_quality_score': completed.aggregate(
                    avg=Avg('quality_score')
                )['avg'] or 0,
                'on_time_percentage': completion_stats['on_time_rate'],
                'efficiency_ratio': self._calculate_efficiency(completed),
                'velocity_trend': completion_stats['velocity']
            },
            'current_sprint': current_progress,
            'skills_development': self._analyze_skills(user, completed)
        }
        
        return Response(response_data)
    
    def _calculate_completion_stats(self, completed_tasks):
        """Calculate historical completion statistics."""
        total = completed_tasks.count()
        if total == 0:
            return {'rate': 0, 'on_time_rate': 0, 'velocity': []}
        
        # Weekly velocity for last 8 weeks
        velocity = []
        for i in range(7, -1, -1):
            week_start = timezone.now() - timedelta(days=(i+1)*7)
            week_end = timezone.now() - timedelta(days=i*7)
            
            week_count = completed_tasks.filter(
                completed_at__gte=week_start,
                completed_at__lt=week_end
            ).count()
            velocity.append({
                'week': week_start.strftime('%Y-%m-%d'),
                'completed': week_count
            })
        
        return {
            'rate': total,  # Total completed
            'on_time_rate': (
                completed_tasks.filter(is_delayed=False).count() / total * 100
            ),
            'velocity': velocity
        }
    
    def _calculate_current_progress(self, in_progress_tasks):
        """Calculate progress percentage for current tasks."""
        tasks_progress = []
        
        for task in in_progress_tasks:
            # Estimate progress based on time elapsed vs planned
            if task.started_at and task.planned_end_date and task.planned_start_date:
                total_duration = (task.planned_end_date - task.planned_start_date).days
                elapsed = (timezone.now().date() - task.started_at.date()).days
                
                if total_duration > 0:
                    progress_pct = min((elapsed / total_duration) * 100, 100)
                else:
                    progress_pct = 50  # Default if no duration planned
            else:
                progress_pct = 25  # Default for started tasks without timeline
            
            tasks_progress.append({
                'task_id': task.id,
                'task_code': task.task_code,
                'title': task.title,
                'progress_percentage': round(progress_pct, 1),
                'hours_logged': task.actual_hours or 0,
                'estimated_remaining': (
                    (task.estimated_hours or 0) - (task.actual_hours or 0)
                    if task.estimated_hours else None
                ),
                'deadline_status': 'overdue' if task.deadline < timezone.now() else (
                    'at_risk' if task.deadline < timezone.now() + timedelta(days=2) else 'on_track'
                )
            })
        
        return {
            'active_tasks': tasks_progress,
            'overall_progress': (
                sum(t['progress_percentage'] for t in tasks_progress) / len(tasks_progress)
                if tasks_progress else 0
            )
        }
    
    def _calculate_efficiency(self, completed_tasks):
        """Calculate estimated vs actual hours ratio."""
        agg = completed_tasks.aggregate(
            total_estimated=Sum('estimated_hours'),
            total_actual=Sum('actual_hours')
        )
        
        estimated = agg['total_estimated'] or 0
        actual = agg['total_actual'] or 0
        
        if estimated == 0 or actual == 0:
            return None
        
        return round(estimated / actual, 2)  # >1 means faster than estimated
    
    def _analyze_skills(self, user, completed_tasks):
        """Analyze skills gained from completed tasks."""
        # Collect skills from completed tasks
        task_skills = []
        for task in completed_tasks:
            if task.required_skills:
                task_skills.extend(task.required_skills)
        
        from collections import Counter
        skill_frequency = Counter(task_skills)
        
        return {
            'most_used_skills': skill_frequency.most_common(5),
            'skill_diversity': len(skill_frequency),
            'user_skills_match': len(
                set(skill_frequency.keys()) & 
                set((user.extracted_skills or []) + (user.declared_skills or []))
            )
        }
