class UserViewSet(viewsets.ModelViewSet):
    """
    ViewSet for User management.
    
    Provides:
    - CRUD operations
    - Authentication (login/logout)
    - Password management
    - Skills management
    - Statistics and analytics
    - Search and filtering
    """
    
    queryset = User.objects.all()
    serializer_class = UserListSerializer
    filter_backends = [filters.SearchFilter, filters.OrderingFilter]
    search_fields = ['email', 'first_name', 'last_name', 'employee_id', 'department']
    ordering_fields = ['date_joined', 'first_name', 'department', 'role']
    ordering = ['-date_joined']
    
    def get_permissions(self):
        if self.action in ['create', 'login']:
            permission_classes = [AllowAny]
        elif self.action in ['list', 'destroy', 'stats', 'bulk_update']:
            permission_classes = [IsAdminOrManager]
        elif self.action in ['retrieve']:
            permission_classes = [IsSelfOrManager]
        elif self.action in ['update', 'partial_update', 'change_password', 'update_skills']:
            permission_classes = [IsSelfOrManager]
        else:
            permission_classes = [IsAuthenticated]
        return [permission() for permission in permission_classes]
    
    def get_serializer_class(self):
        if self.action == 'create':
            return UserCreateSerializer
        elif self.action in ['update', 'partial_update']:
            return UserUpdateSerializer
        elif self.action == 'retrieve':
            return UserDetailSerializer
        elif self.action == 'change_password':
            return UserPasswordChangeSerializer
        elif self.action == 'update_skills':
            return UserSkillsUpdateSerializer
        elif self.action == 'login':
            return UserLoginSerializer
        elif self.action == 'stats':
            return UserStatsSerializer
        elif self.action == 'search':
            return UserSearchSerializer
        return UserListSerializer
    
    def get_queryset(self):
        """
        Filter users based on role and query parameters.
        """
        queryset = User.objects.all()
        
        # Filter by query params
        department = self.request.query_params.get('department')
        if department:
            queryset = queryset.filter(department__iexact=department)
        
        role = self.request.query_params.get('role')
        if role:
            queryset = queryset.filter(role=role)
        
        is_active = self.request.query_params.get('is_active')
        if is_active is not None:
            queryset = queryset.filter(is_active=is_active.lower() == 'true')
        
        skill = self.request.query_params.get('skill')
        if skill:
            queryset = queryset.filter(
                Q(extracted_skills__icontains=skill) | 
                Q(declared_skills__icontains=skill)
            )
        
        employment_type = self.request.query_params.get('employment_type')
        if employment_type:
            queryset = queryset.filter(employment_type=employment_type)
        
        # Date range filters
        date_joined_after = self.request.query_params.get('date_joined_after')
        if date_joined_after:
            queryset = queryset.filter(date_joined__gte=date_joined_after)
        
        date_joined_before = self.request.query_params.get('date_joined_before')
        if date_joined_before:
            queryset = queryset.filter(date_joined__lte=date_joined_before)
        
        # Non-admin users can only see active users in their department
        user = self.request.user
        if not user.is_authenticated or user.role not in ['admin', 'manager']:
            queryset = queryset.filter(is_active=True)
            if user.role == 'team_lead':
                queryset = queryset.filter(department=user.department)
        
        return queryset.select_related().prefetch_related(
            'assigned_tasks',
            'attendances'
        )
    
    def perform_create(self, serializer):
        """Create user and generate auth token."""
        user = serializer.save()
        Token.objects.create(user=user)
        return user
    
    @action(detail=False, methods=['post'])
    def login(self, request):
        """
        Authenticate user and return token.
        """
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        user = serializer.validated_data['user']
        
        # Get or create token
        token, created = Token.objects.get_or_create(user=user)
        
        # Update last login
        user.last_login = timezone.now()
        user.save()
        
        return Response({
            'token': token.key,
            'user_id': user.id,
            'employee_id': user.employee_id,
            'email': user.email,
            'full_name': user.get_full_name(),
            'role': user.role,
            'department': user.department,
        })
    
    @action(detail=False, methods=['post'])
    def logout(self, request):
        """
        Logout user by deleting token.
        """
        if hasattr(request.user, 'auth_token'):
            request.user.auth_token.delete()
        return Response({'message': 'Successfully logged out.'})
    
    @action(detail=False, methods=['get'])
    def me(self, request):
        """
        Get current user profile.
        """
        serializer = UserDetailSerializer(request.user)
        return Response(serializer.data)
    
    @action(detail=True, methods=['post'])
    def change_password(self, request, pk=None):
        """
        Change user password.
        """
        user = self.get_object()
        
        # Check permissions
        if request.user != user and request.user.role not in ['admin', 'manager']:
            return Response(
                {'error': 'Can only change your own password.'},
                status=status.HTTP_403_FORBIDDEN
            )
        
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        
        user.set_password(serializer.validated_data['new_password'])
        user.save()
        
        # Invalidate old token
        if hasattr(user, 'auth_token'):
            user.auth_token.delete()
        
        return Response({
            'message': 'Password changed successfully. Please login again.',
            'user_id': user.id
        })
    
    @action(detail=True, methods=['patch'])
    def update_skills(self, request, pk=None):
        """
        Update user skills (declared or extracted).
        """
        user = self.get_object()
        
        # Only self, admin, or manager can update skills
        if request.user != user and request.user.role not in ['admin', 'manager']:
            return Response(
                {'error': 'Permission denied.'},
                status=status.HTTP_403_FORBIDDEN
            )
        
        serializer = self.get_serializer(user, data=request.data, partial=True)
        serializer.is_valid(raise_exception=True)
        serializer.save()
        
        return Response({
            'message': 'Skills updated successfully.',
            'declared_skills': user.declared_skills,
            'extracted_skills': user.extracted_skills,
            'total_skills': len(user.declared_skills) + len(user.extracted_skills)
        })
    
    @action(detail=False, methods=['post'])
    def search(self, request):
        """
        Advanced user search with filters.
        """
        serializer = UserSearchSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        
        params = serializer.validated_data
        queryset = self.get_queryset()
        
        # Text search across multiple fields
        query = params.get('query')
        if query:
            queryset = queryset.filter(
                Q(first_name__icontains=query) |
                Q(last_name__icontains=query) |
                Q(email__icontains=query) |
                Q(employee_id__icontains=query) |
                Q(designation__icontains=query)
            )
        
        # Apply other filters
        if params.get('department'):
            queryset = queryset.filter(department=params['department'])
        
        if params.get('role'):
            queryset = queryset.filter(role=params['role'])
        
        if params.get('skill'):
            skill = params['skill'].lower()
            queryset = queryset.filter(
                Q(extracted_skills__contains=[skill]) |
                Q(declared_skills__contains=[skill])
            )
        
        if params.get('is_active') is not None:
            queryset = queryset.filter(is_active=params['is_active'])
        
        # Availability filter (requires annotation)
        availability = params.get('availability_status', 'any')
        if availability != 'any':
            # Annotate with active task count
            queryset = queryset.annotate(
                active_tasks=Count('assigned_tasks', filter=Q(
                    assigned_tasks__status__in=['todo', 'in_progress', 'in_review']
                ))
            )
            
            if availability == 'available':
                queryset = queryset.filter(active_tasks__lte=3)
            elif availability == 'busy':
                queryset = queryset.filter(active_tasks__gt=3, active_tasks__lte=5)
            elif availability == 'overloaded':
                queryset = queryset.filter(active_tasks__gt=5)
        
        # Serialize results
        page = self.paginate_queryset(queryset)
        if page is not None:
            serializer = UserListSerializer(page, many=True)
            return self.get_paginated_response(serializer.data)
        
        serializer = UserListSerializer(queryset, many=True)
        return Response(serializer.data)
    
    @action(detail=True, methods=['get'])
    def stats(self, request, pk=None):
        """
        Get detailed statistics for a user (ML features).
        """
        user = self.get_object()
        
        # Calculate temporal features
        tenure_days = (timezone.now().date() - user.date_joined).days
        join_month = user.date_joined.month
        join_quarter = (user.date_joined.month - 1) // 3 + 1
        
        # Task statistics
        completed_tasks = Task.objects.filter(assignee=user, status='completed')
        total_completed = completed_tasks.count()
        
        avg_completion_time = 0
        if total_completed > 0:
            completion_times = [
                (task.completed_at - task.created_at).days 
                for task in completed_tasks 
                if task.completed_at and task.created_at
            ]
            avg_completion_time = sum(completion_times) / len(completion_times) if completion_times else 0
        
        on_time = completed_tasks.filter(is_delayed=False).count()
        on_time_rate = (on_time / total_completed * 100) if total_completed > 0 else 0
        
        current_active = Task.objects.filter(
            assignee=user,
            status__in=['todo', 'in_progress', 'in_review']
        ).count()
        
        # Quality metrics
        quality_scores = completed_tasks.exclude(quality_score__isnull=True).values_list('quality_score', flat=True)
        avg_quality = sum(quality_scores) / len(quality_scores) if quality_scores else 0
        
        rework_tasks = completed_tasks.filter(updates__update_type='rework').distinct().count()
        rework_rate = (rework_tasks / total_completed * 100) if total_completed > 0 else 0
        
        # Attendance metrics
        attendance_records = Attendance.objects.filter(user=user)
        total_meetings = attendance_records.count()
        attended = attendance_records.filter(attended=True).count()
        attendance_rate = (attended / total_meetings * 100) if total_meetings > 0 else 0
        
        avg_participation = attendance_records.filter(
            participation_score__isnull=False
        ).aggregate(avg=Avg('participation_score'))['avg'] or 0
        
        # Cross-department collaboration
        cross_dept = Task.objects.filter(
            assignee=user
        ).exclude(creator__department=user.department).distinct().count()
        
        # Skills
        all_skills = set(user.extracted_skills + user.declared_skills)
        skill_count = len(all_skills)
        
        # Calculate skill diversity (unique departments where skills are used)
        skill_diversity = Task.objects.filter(
            assignee=user
        ).values('creator__department').distinct().count()
        
        stats_data = {
            'user_id': user.id,
            'employee_id': user.employee_id,
            'full_name': user.get_full_name(),
            'department': user.department,
            'role': user.role,
            'tenure_days': tenure_days,
            'join_month': join_month,
            'join_quarter': join_quarter,
            'total_tasks_completed': total_completed,
            'avg_completion_time_days': round(avg_completion_time, 2),
            'on_time_rate': round(on_time_rate, 2),
            'current_active_tasks': current_active,
            'avg_quality_score': round(avg_quality, 2),
            'rework_rate': round(rework_rate, 2),
            'meeting_attendance_rate': round(attendance_rate, 2),
            'avg_participation_score': round(avg_participation, 2),
            'cross_department_collaborations': cross_dept,
            'skill_count': skill_count,
            'skill_diversity_score': skill_diversity,
            'top_skills': list(all_skills)[:5],
        }
        
        serializer = UserStatsSerializer(stats_data)
        return Response(serializer.data)
    
    @action(detail=False, methods=['get'])
    def departments(self, request):
        """
        Get list of all departments.
        """
        departments = User.objects.values_list('department', flat=True).distinct().order_by('department')
        return Response({'departments': list(departments)})
    
    @action(detail=False, methods=['get'])
    def skills_directory(self, request):
        """
        Get aggregated skills across all users.
        """
        from collections import Counter
        
        all_skills = []
        for user in User.objects.only('extracted_skills', 'declared_skills'):
            all_skills.extend(user.extracted_skills)
            all_skills.extend(user.declared_skills)
        
        skill_counts = Counter(skill.lower() for skill in all_skills if skill)
        
        return Response({
            'total_unique_skills': len(skill_counts),
            'top_skills': skill_counts.most_common(20),
            'skill_distribution': dict(skill_counts)
        })
    
    @action(detail=False, methods=['post'])
    def bulk_update(self, request):
        """
        Bulk update user status or department (admin only).
        """
        user_ids = request.data.get('user_ids', [])
        update_data = request.data.get('update_data', {})
        
        if not user_ids:
            return Response({'error': 'No user IDs provided.'}, status=status.HTTP_400_BAD_REQUEST)
        
        allowed_fields = ['department', 'role', 'is_active', 'employment_type']
        filtered_data = {k: v for k, v in update_data.items() if k in allowed_fields}
        
        if not filtered_data:
            return Response(
                {'error': f'No valid fields to update. Allowed: {allowed_fields}'},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        updated_count = User.objects.filter(id__in=user_ids).update(**filtered_data)
        
        return Response({
            'message': f'Updated {updated_count} users.',
            'updated_fields': list(filtered_data.keys())
        })
    
    @action(detail=True, methods=['get'])
    def timeline(self, request, pk=None):
        """
        Get user's activity timeline for a date range.
        """
        user = self.get_object()
        
        date_from = request.query_params.get('date_from')
        date_to = request.query_params.get('date_to')
        
        if not date_from:
            date_from = (timezone.now() - timedelta(days=30)).date()
        if not date_to:
            date_to = timezone.now().date()
        
        # Get tasks created/completed in range
        tasks = Task.objects.filter(
            Q(assignee=user) | Q(creator=user),
            Q(created_at__date__range=[date_from, date_to]) |
            Q(completed_at__date__range=[date_from, date_to])
        ).order_by('-created_at')
        
        # Get attendances in range
        attendances = Attendance.objects.filter(
            user=user,
            meeting__scheduled_date__range=[date_from, date_to]
        ).select_related('meeting')
        
        # Get time entries in range
        time_entries = TaskTimeEntry.objects.filter(
            user=user,
            work_date__range=[date_from, date_to]
        )
        
        timeline = []
        
        for task in tasks:
            timeline.append({
                'date': task.created_at.date(),
                'type': 'task_created',
                'title': task.title,
                'status': task.status,
                'reference_id': task.id
            })
            if task.completed_at and task.status == 'completed':
                timeline.append({
                    'date': task.completed_at.date(),
                    'type': 'task_completed',
                    'title': task.title,
                    'status': task.status,
                    'reference_id': task.id
                })
        
        for attendance in attendances:
            timeline.append({
                'date': attendance.meeting.scheduled_date,
                'type': 'meeting_attended' if attendance.attended else 'meeting_invited',
                'title': attendance.meeting.title,
                'participation_score': attendance.participation_score,
                'reference_id': attendance.meeting.id
            })
        
        # Sort by date
        timeline.sort(key=lambda x: x['date'], reverse=True)
        
        return Response({
            'user_id': user.id,
            'date_range': {'from': date_from, 'to': date_to},
            'events': timeline,
            'summary': {
                'tasks_created': len([t for t in timeline if t['type'] == 'task_created']),
                'tasks_completed': len([t for t in timeline if t['type'] == 'task_completed']),
                'meetings_attended': len([t for t in timeline if t['type'] == 'meeting_attended']),
            }
        })

