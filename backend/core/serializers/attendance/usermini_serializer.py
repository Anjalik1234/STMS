from rest_framework import serializers
from django.utils import timezone
from datetime import timedelta


class UserMiniSerializer(serializers.ModelSerializer):
    """Minimal user info for nested serialization."""
    
    class Meta:
        model = User
        fields = ['id', 'employee_id', 'first_name', 'last_name', 'email', 'department']