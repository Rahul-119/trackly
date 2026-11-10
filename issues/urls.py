from django.urls import path
from .views import ProjectListView, ProjectDetailView, ProjectMemberListView

urlpatterns = [
    path("projects/", ProjectListView.as_view()),
    path("projects/<slug:slug>/", ProjectDetailView.as_view()),
    path("projects/<slug:slug>/members/", ProjectMemberListView.as_view()),
]