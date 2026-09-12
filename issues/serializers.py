from rest_framework import serializers
from issues.models import Project

class ProjectSerializer(serializers.ModelSerializer):
    class Meta:
        model = Project
        fields = ["public_id", "name", "description", "slug", "created_at", "updated_at"]
        read_only_fields = ["public_id", "created_at", "updated_at"]
