from rest_framework import serializers
from django.contrib.auth import authenticate
from django.contrib.auth.password_validation import validate_password
from django.core.exceptions import ValidationError
from django.db.models import Count, Avg, Q
from datetime import datetime, timedelta

from .models import User, Task, Attendance, TaskTimeEntry


class UserManagerSerializer(serializers.ModelSerializer):
    """Minimal user info for internal references."""
    
    class Meta:
        model = User
        fields = ['id', 'employee_id', 'first_name', 'last_name', 'email', 'department', 'role']