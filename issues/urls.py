from django.urls import path
from .views import (
    IssueDetailView,
    IssueListCreateView,
    ProjectListView,
    ProjectDetailView,
    ProjectMemberListView,
    ProjectMemberDeleteView,
    LabelListCreateView,
    LabelDetailView,
    IssueLabelListCreateView,
    IssueLabelDestroyView
)

urlpatterns = [
    path("projects/", ProjectListView.as_view()),
    path("projects/<slug:project_slug>/", ProjectDetailView.as_view()),
    path("projects/<slug:project_slug>/members/", ProjectMemberListView.as_view()),
    path("projects/<slug:project_slug>/members/<int:user_id>/", ProjectMemberDeleteView.as_view()),
    path("projects/<slug:project_slug>/issues/", IssueListCreateView.as_view()),
    path("projects/<slug:project_slug>/issues/<uuid:public_id>/", IssueDetailView.as_view()),
    path("labels/", LabelListCreateView.as_view()),
    path("labels/<slug:label_slug>/", LabelDetailView.as_view()),
    path("projects/<slug:project_slug>/issues/<uuid:public_id>/labels/", IssueLabelListCreateView.as_view()),
    path("projects/<slug:project_slug>/issues/<uuid:public_id>/labels/<slug:label_slug>/", IssueLabelDestroyView.as_view()),
]