from rest_framework import serializers
from issues.models import Issue, IssueLabel, Label, Project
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
        fields = [
            "public_id",
            "name",
            "description",
            "slug",
            "owner",
            "created_by",
            "created_at",
            "updated_at",
        ]
        read_only_fields = [
            "public_id",
            "created_at",
            "updated_at",
            "owner",
            "created_by",
        ]


User = get_user_model()


class ProjectMemberSerializer(serializers.ModelSerializer):
    class Meta:
        model = User
        fields = ["id", "username", "email"]


class IssueSerializer(serializers.ModelSerializer):

    class Meta:
        model = Issue
        fields = [
            "public_id",
            "name",
            "description",
            "status",
            "priority",
            "project",
            "assignee",
            "reporter",
            "created_at",
            "updated_at",
        ]
        read_only_fields = [
            "public_id",
            "created_at",
            "updated_at",
            "reporter",
            "project",
        ]

    def validate_assignee(self, value):

        assignee = value

        project = (
            self.instance.project
            if self.instance
            else self.context["view"].get_project()
        )

        if assignee and project:
            if not project.members.filter(id=assignee.id).exists():
                raise serializers.ValidationError(
                    {"assignee": "Assignee must be a member of this project."}
                )

        return value

class LabelSerializer(serializers.ModelSerializer):
    class Meta:
        model = Label
        fields = '__all__'
        read_only_fields = ['created_at', 'created_by']

    def validate_slug(self, value):
        queryset = Label.objects.filter(slug=value)

        if self.instance:
            queryset = queryset.exclude(pk=self.instance.pk)

        if queryset.exists():
            raise serializers.ValidationError(
                "This label already exists."
            )

        return value

class IssueLabelSerializer(serializers.ModelSerializer):
    class Meta:
        model = IssueLabel
        fields = ['label', 'issue', 'created_at']
        read_only_fields = ['label', 'issue', 'created_at']