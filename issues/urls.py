from django.urls import path
from .views import (
    IssueDetailView,
    IssueListCreateView,
    ProjectListView,
    ProjectDetailView,
    ProjectMemberListView,
    ProjectMemberDeleteView,
)

urlpatterns = [
    path("projects/", ProjectListView.as_view()),
    path("projects/<slug:slug>/", ProjectDetailView.as_view()),
    path("projects/<slug:slug>/members/", ProjectMemberListView.as_view()),
    path("projects/<slug:slug>/members/<int:user_id>/", ProjectMemberDeleteView.as_view()),
    path("projects/<slug:slug>/issues/", IssueListCreateView.as_view()),
    path("projects/<slug:slug>/issues/<uuid:public_id>/", IssueDetailView.as_view()),
]