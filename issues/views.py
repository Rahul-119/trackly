from typing import Any

from django.contrib.auth import get_user_model
from django.shortcuts import get_object_or_404
from django.db import transaction

from rest_framework import status
from rest_framework.permissions import SAFE_METHODS, IsAuthenticated
from rest_framework.generics import (
    ListCreateAPIView,
    RetrieveUpdateDestroyAPIView,
    DestroyAPIView,
)
from rest_framework.request import Request
from rest_framework.response import Response
from rest_framework import serializers
from rest_framework.exceptions import NotFound, PermissionDenied, ValidationError
from rest_framework.filters import SearchFilter, OrderingFilter

from issues.filters import IssueFilter
from issues.models import Issue, Label, Project, ProjectSlug, IssueLabel
from issues.serializers import (
    IssueLabelSerializer,
    IssueSerializer,
    LabelSerializer,
    ProjectMemberSerializer,
    ProjectSerializer,
)
from issues.permissions import (
    IsLabelCreatorOrAdmin,
    IsProjectMember,
    IsProjectOwner,
    IsReporterOrAssignee,
    IssueLabelPermission,
    IssuePermission,
)
from issues.utils import get_project_by_slug

from django_filters.rest_framework import DjangoFilterBackend

# Create your views here.


class ProjectListView(ListCreateAPIView):
    serializer_class = ProjectSerializer
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        return Project.objects.filter(members=self.request.user)

    @transaction.atomic
    def perform_create(self, serializer):
        project = serializer.save(owner=self.request.user, created_by=self.request.user)

        ProjectSlug.objects.create(project=project, slug=project.slug)

        project.members.add(self.request.user)


class ProjectDetailView(RetrieveUpdateDestroyAPIView):
    queryset = Project.objects.all()
    serializer_class = ProjectSerializer
    lookup_field = "slug"

    def get_permissions(self):
        if self.request.method in SAFE_METHODS:
            permission_classes = [IsAuthenticated, IsProjectMember]
        else:
            permission_classes = [IsAuthenticated, IsProjectOwner]

        return [permission() for permission in permission_classes]

    def destroy(self, request, *args, **kwargs):
        instance = self.get_object()
        self.perform_destroy(instance)

        return Response(
            {"message": "Project deleted successfully"}, status=status.HTTP_200_OK
        )

    @transaction.atomic
    def perform_update(self, serializer):
        project = serializer.instance

        old_slug = project.slug
        new_slug = serializer.validated_data.get("slug", old_slug)

        if new_slug != old_slug:
            slug_exists = ProjectSlug.objects.filter(slug=new_slug).exists()

            if slug_exists:
                raise serializers.ValidationError(
                    {"slug": ["This slug has already been used."]}
                )

        project = serializer.save()

        if new_slug != old_slug:
            ProjectSlug.objects.create(project=project, slug=new_slug)

    def get_object(self, *args, **kwargs):
        slug = self.kwargs["project_slug"]
        project = get_project_by_slug(slug)

        self.check_object_permissions(self.request, project)

        return project


class ProjectMemberListView(ListCreateAPIView):
    serializer_class = ProjectMemberSerializer

    def get_permissions(self):
        if self.request.method == "POST":
            permission_classes = [IsAuthenticated, IsProjectOwner]
        else:
            permission_classes = [IsAuthenticated, IsProjectMember]

        return [permission() for permission in permission_classes]

    def get_project(self):
        project = get_project_by_slug(self.kwargs["project_slug"])

        self.check_object_permissions(self.request, project)

        return project

    def get_queryset(self):
        project = self.get_project()

        return project.members.all()

    def create(self, request, *args, **kwargs):
        project = self.get_project()

        user_id = request.data.get("user_id")

        if not user_id:
            return Response(
                {"error": "user_id is required"}, status=status.HTTP_400_BAD_REQUEST
            )

        User = get_user_model()

        user = get_object_or_404(User, id=user_id)

        if project.members.filter(id=user_id).exists():
            return Response(
                {"error": "User is already a project member"},
                status=status.HTTP_400_BAD_REQUEST,
            )

        project.members.add(user)

        return Response(
            {"message": "User added to project successfully"},
            status=status.HTTP_201_CREATED,
        )


User = get_user_model()


class ProjectMemberDeleteView(DestroyAPIView):
    permission_classes = [IsAuthenticated, IsProjectOwner]

    def destroy(self, request, *args, **kwargs):
        project = get_project_by_slug(self.kwargs["project_slug"])

        user_id = self.kwargs["user_id"]

        self.check_object_permissions(request, project)

        user = User.objects.filter(id=user_id).first()

        if not user:
            raise NotFound("User not found.")

        if user == project.owner:
            raise ValidationError("Project owner cannot be removed.")

        if not project.members.filter(id=user_id).exists():
            raise NotFound("User is not a member of this project.")

        project.members.remove(user)

        return Response(
            {"message": "Project member removed successfully."},
            status=status.HTTP_200_OK,
        )


class IssueListCreateView(ListCreateAPIView):
    serializer_class = IssueSerializer
    permission_classes = [IsAuthenticated]
    filter_backends = [DjangoFilterBackend, SearchFilter, OrderingFilter]
    search_fields = ["name"]
    ordering_fields = ["created_at"]
    filterset_class = IssueFilter

    def get_project(self):
        return get_project_by_slug(slug=self.kwargs["project_slug"])

    def get_queryset(self):
        project = self.get_project()

        if not project.members.filter(pk=self.request.user.pk).exists():
            raise PermissionDenied(
                "You must be a member of this project to see issues."
            )

        return Issue.objects.filter(project=project, is_deleted=False)

    def perform_create(self, serializer):
        project = self.get_project()

        reporter = self.request.user
        if not project.members.filter(pk=reporter.pk).exists():
            raise PermissionDenied(
                "You must be a member of this project to create issues."
            )

        serializer.save(project=project, reporter=reporter)


class IssueDetailView(RetrieveUpdateDestroyAPIView):
    serializer_class = IssueSerializer
    permission_classes = [IsAuthenticated, IssuePermission]
    lookup_field = "public_id"

    def get_queryset(self):
        project = get_project_by_slug(self.kwargs["project_slug"])
        return Issue.objects.filter(project=project, is_deleted=False)

    def perform_destroy(self, instance):
        instance.is_deleted = True
        instance.save(update_fields=["is_deleted"])


class LabelListCreateView(ListCreateAPIView):
    queryset = Label.objects.all()
    serializer_class = LabelSerializer
    permission_classes = [IsAuthenticated]

    def perform_create(self, serializer):
        serializer.save(created_by=self.request.user)


class LabelDetailView(RetrieveUpdateDestroyAPIView):
    queryset = Label.objects.all()
    serializer_class = LabelSerializer
    permission_classes = [IsAuthenticated]
    lookup_field = "slug"
    lookup_url_kwarg = "label_slug"

    def get_permissions(self):
        permission_classes = super().get_permissions()

        if self.request.method in ["PUT", "PATCH", "DELETE"]:
            permission_classes = [IsAuthenticated(), IsLabelCreatorOrAdmin()]

        return permission_classes


class IssueLabelListCreateView(ListCreateAPIView):
    request: Request
    serializer_class = IssueLabelSerializer
    permission_classes = [IsAuthenticated, IssueLabelPermission]

    def get_queryset(self):
        project = get_project_by_slug(self.kwargs["project_slug"])

        issue = get_object_or_404(
            Issue,
            public_id=self.kwargs["public_id"],
            project=project,
            is_deleted=False,
        )

        self.check_object_permissions(self.request, issue)

        return IssueLabel.objects.filter(issue=issue)

    def perform_create(self, serializer):
        project = get_project_by_slug(self.kwargs["project_slug"])

        issue = get_object_or_404(
            Issue, public_id=self.kwargs["public_id"], project=project, is_deleted=False
        )

        self.check_object_permissions(self.request, issue)

        data: Any = self.request.data

        label_slug = data.get("label_slug")

        if not label_slug:
            raise ValidationError({"label_slug": "This field is required."})

        label = get_object_or_404(Label, slug=label_slug)

        if IssueLabel.objects.filter(issue=issue, label=label).exists():
            raise ValidationError("This label is already assigned to this issue.")

        serializer.save(label=label, issue=issue)


class IssueLabelDestroyView(DestroyAPIView):
    permission_classes = [IsAuthenticated, IssueLabelPermission]
    lookup_field = "label__slug"
    lookup_url_kwarg = "label_slug"

    def get_queryset(self):
        project = get_project_by_slug(self.kwargs["project_slug"])

        return IssueLabel.objects.filter(
            label__slug=self.kwargs["label_slug"],
            issue__public_id=self.kwargs["public_id"],
            issue__project=project,
            issue__is_deleted=False,
        ).select_related("issue", "label")
