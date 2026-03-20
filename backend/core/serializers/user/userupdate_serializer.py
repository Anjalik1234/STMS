from rest_framework import serializers
from django.contrib.auth import authenticate
from django.contrib.auth.password_validation import validate_password
from django.core.exceptions import ValidationError
from django.db.models import Count, Avg, Q
from datetime import datetime, timedelta

from .models import User, Task, Attendance, TaskTimeEntry

class UserUpdateSerializer(serializers.ModelSerializer):
    """Serializer for updating user profile."""
    
    class Meta:
        model = User
        fields = [
            'first_name',
            'last_name',
            'phone',
            'department',
            'designation',
            'role',
            'employment_type',
            'is_active',
            'declared_skills',
            'preferred_work_start',
            'preferred_work_end',
            'timezone',
        ]
    
    def validate_role(self, value):
        """Only admins can change roles to admin/manager."""
        request = self.context.get('request')
        if value in ['admin', 'manager'] and request.user.role != 'admin':
            raise serializers.ValidationError("Only admins can assign admin/manager roles.")
        return value