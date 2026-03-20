from rest_framework import serializers
from django.contrib.auth import authenticate
from django.contrib.auth.password_validation import validate_password
from django.core.exceptions import ValidationError
from django.db.models import Count, Avg, Q
from datetime import datetime, timedelta

from .models import User, Task, Attendance, TaskTimeEntry

class UserListSerializer(serializers.ModelSerializer):
    """Serializer for user list views with essential info."""
    
    full_name = serializers.CharField(source='get_full_name', read_only=True)
    skills_count = serializers.SerializerMethodField()
    
    class Meta:
        model = User
        fields = [
            'id',
            'employee_id',
            'first_name',
            'last_name',
            'full_name',
            'email',
            'department',
            'designation',
            'role',
            'employment_type',
            'is_active',
            'date_joined',
            'skills_count',
        ]
    
    def get_skills_count(self, obj: User) -> int:
        return len(obj.extracted_skills) + len(obj.declared_skills)
