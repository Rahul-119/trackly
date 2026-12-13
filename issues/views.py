from django.contrib.auth import get_user_model
from django.shortcuts import get_object_or_404
from django.db import transaction

from rest_framework import status
from rest_framework.permissions import IsAuthenticated
from rest_framework.generics import (
    ListCreateAPIView,
    RetrieveUpdateDestroyAPIView,
    DestroyAPIView,
)
from rest_framework.response import Response
from rest_framework import serializers
from rest_framework.exceptions import NotFound, PermissionDenied, ValidationError

from issues.models import Issue, Project, ProjectSlug
from issues.serializers import (
    IssueSerializer,
    ProjectMemberSerializer,
    ProjectSerializer,
)
from issues.permissions import IsProjectMember, IsProjectOwner, IssuePermission
from issues.utils import get_project_by_slug

# Create your views here.


class ProjectListView(ListCreateAPIView):
    queryset = Project.objects.all()
    serializer_class = ProjectSerializer
    permission_classes = [IsAuthenticated]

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
        if self.request.method in ["GET", "HEAD", "OPTIONS"]:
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
        slug = self.kwargs["slug"]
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
        project = get_project_by_slug(self.kwargs["slug"])

        self.check_object_permissions(self.request, project)

        return project

    def get_queryset(self):
        project = self.get_project()

        self.check_object_permissions(self.request, project)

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
        project = get_project_by_slug(self.kwargs["slug"])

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

    def get_project(self):
        return get_project_by_slug(slug=self.kwargs["slug"])

    def get_queryset(self):
        project = self.get_project()

        if not project.members.filter(pk=self.request.user.pk).exists():
            raise PermissionDenied(
                "You must be a member of this project to see issues."
            )

        return Issue.objects.filter(project=project)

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

    def get_queryset(self):
        return Issue.objects.filter(project__slug=self.kwargs["slug"], is_deleted=False)

    def perform_destroy(self, instance):
        instance.is_deleted = True
        instance.save(update_fields=["is_deleted"])
