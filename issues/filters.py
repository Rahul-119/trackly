from django_filters import FilterSet

from issues.models import Issue


class IssueFilter(FilterSet):
    class Meta:
        model = Issue
        fields = ['status', 'priority', 'reporter', 'assignee']