from rest_framework.permissions import BasePermission
from rest_framework.permissions import SAFE_METHODS

from issues.models import IssueLabel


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


class IssueLabelPermission(BasePermission):
    def has_object_permission(self, request, view, obj):
        issue = obj.issue if isinstance(obj, IssueLabel) else obj

        if request.method in SAFE_METHODS or request.method == "POST":
            return IsProjectMember().has_object_permission(request, view, issue.project)

        return IsReporterOrAssignee().has_object_permission(request, view, issue)


class IsLabelCreatorOrAdmin(BasePermission):
    def has_object_permission(self, request, view, obj):
        return obj.created_by == request.user or request.user.is_staff
