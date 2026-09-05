from django.contrib import admin
from .models import Project, Issue, IssueLabel, Comment, Label

# Register your models here.
admin.site.register(Project)
admin.site.register(Issue)
admin.site.register(IssueLabel)
admin.site.register(Comment)
admin.site.register(Label)

