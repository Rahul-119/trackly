from rest_framework import serializers
from issues.models import Project
from django.contrib.auth import get_user_model
class ProjectSerializer(serializers.ModelSerializer):
    def to_internal_value(self, data):
        forbidden_fields = ["owner", "created_by"]

        errors = {}
        for field in forbidden_fields:
            if field in data:
                errors[field] = ["You cannot change this field."]

        if errors:
            raise serializers.ValidationError(errors)
            
        return super().to_internal_value(data)

    class Meta:
        model = Project
        fields = ["public_id", "name", "description", "slug", "owner", "created_by", "created_at", "updated_at"]
        read_only_fields = ["public_id", "created_at", "updated_at", "owner", "created_by"]

User = get_user_model()
class ProjectMemberSerializer(serializers.ModelSerializer):
    class Meta:
        model = User
        fields = ["id", "username", "email"] 

