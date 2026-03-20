from rest_framework import serializers
from django.contrib.auth import authenticate
from django.contrib.auth.password_validation import validate_password
from django.core.exceptions import ValidationError
from django.db.models import Count, Avg, Q
from datetime import datetime, timedelta

from .models import User, Task, Attendance, TaskTimeEntry

class UserSearchSerializer(serializers.Serializer):
    """Serializer for user search parameters."""
    
    query = serializers.CharField(required=False, allow_blank=True)
    department = serializers.CharField(required=False, allow_blank=True)
    role = serializers.ChoiceField(choices=User.Role.choices, required=False)
    skill = serializers.CharField(required=False, allow_blank=True)
    is_active = serializers.BooleanField(required=False)
    date_joined_after = serializers.DateField(required=False)
    date_joined_before = serializers.DateField(required=False)
    availability_status = serializers.ChoiceField(
        choices=['available', 'busy', 'overloaded', 'any'],
        required=False,
        default='any'
    )