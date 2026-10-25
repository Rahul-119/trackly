from rest_framework import status
from rest_framework.permissions import IsAuthenticated
from rest_framework.generics import ListCreateAPIView, RetrieveUpdateDestroyAPIView
from rest_framework.response import Response
from rest_framework import serializers

from issues.models import Project, ProjectSlug
from issues.serializers import ProjectSerializer
from issues.permissions import IsProjectMember, IsProjectOwner

from django.db import transaction
from django.http import Http404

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
    
        return Response({"message": "Project deleted successfully"}, status=status.HTTP_200_OK)

    @transaction.atomic
    def perform_update(self, serializer):
        project = serializer.instance

        old_slug = project.slug
        new_slug = serializer.validated_data.get("slug", old_slug)

        if new_slug != old_slug:
            slug_exists = ProjectSlug.objects.filter(slug=new_slug).exists()
            
            if slug_exists:
                raise serializers.ValidationError({
                    "slug": ["This slug has already been used."]
                })

        project = serializer.save()

        if new_slug != old_slug:
            ProjectSlug.objects.create(project=project, slug=new_slug)

    def get_object(self, *args, **kwargs):
        slug = self.kwargs["slug"]
        project = Project.objects.filter(slug=slug).first()

        if project is None:
            slug_record = ProjectSlug.objects.filter(slug=slug).first()

            if slug_record:
                project = slug_record.project

        if project is None:
            raise Http404

        self.check_object_permissions(self.request, project)

        return project