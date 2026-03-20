from rest_framework import viewsets, status, filters, generics
from rest_framework.decorators import action, permission_classes
from rest_framework.response import Response
from rest_framework.permissions import IsAuthenticated, AllowAny, IsAdminUser
from rest_framework.authtoken.models import Token
from django.db.models import Count, Q, Avg, F, Prefetch
from django.utils import timezone
from datetime import datetime, timedelta

from .models import User, Task, Attendance, TaskTimeEntry
from .serializers import (
    UserListSerializer,
    UserDetailSerializer,
    UserCreateSerializer,
    UserUpdateSerializer,
    UserSkillsUpdateSerializer,
    UserPasswordChangeSerializer,
    UserLoginSerializer,
    UserStatsSerializer,
    UserSearchSerializer,
    UserManagerSerializer,
)

class IsSelfOrManager(IsAuthenticated):
    """Users can access their own data, managers can access all."""
    
    def has_object_permission(self, request, view, obj):
        if request.user.role in ['admin', 'manager']:
            return True
        return obj.id == request.user.id