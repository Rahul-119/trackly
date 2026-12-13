from rest_framework.permissions import BasePermission
from rest_framework.permissions import SAFE_METHODS


class IsProjectMember(BasePermission):
    def has_object_permission(self, request, view, obj):
        return obj.members.filter(id=request.user.id).exists()


class IsProjectOwner(BasePermission):
    def has_object_permission(self, request, view, obj):
        return obj.owner == request.user


class IsReporterOrAssignee(BasePermission):
    def has_object_permission(self, request, view, obj):
        return obj.assignee == request.user or obj.reporter == request.user


class IssuePermission(BasePermission):

    def has_object_permission(self, request, view, obj):
        if request.method in SAFE_METHODS:
            return IsProjectMember().has_object_permission(request, view, obj.project)

        if request.method in ["PUT", "PATCH"]:
            return IsReporterOrAssignee().has_object_permission(request, view, obj)

        if request.method == "DELETE":
            return IsProjectOwner().has_object_permission(
                request, view, obj.project
            ) or IsReporterOrAssignee().has_object_permission(request, view, obj)
        return False
