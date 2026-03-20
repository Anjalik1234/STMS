from rest_framework import serializers
from django.contrib.auth import authenticate
from django.contrib.auth.password_validation import validate_password
from django.core.exceptions import ValidationError
from django.db.models import Count, Avg, Q
from datetime import datetime, timedelta

from .models import User, Task, Attendance, TaskTimeEntry

class UserSkillsUpdateSerializer(serializers.ModelSerializer):
    """Dedicated serializer for skills management."""
    
    class Meta:
        model = User
        fields = ['declared_skills', 'extracted_skills']
    
    def validate_declared_skills(self, value):
        if not isinstance(value, list):
            raise serializers.ValidationError("Skills must be a list.")
        return [skill.lower().strip() for skill in value if skill]