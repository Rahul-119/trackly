from django.http import Http404

from .models import Project, ProjectSlug

def get_project_by_slug(slug):
    project = Project.objects.filter(slug=slug).first()
    
    if project is None:
        slug_record = ProjectSlug.objects.filter(slug=slug).first()

        if slug_record:
            project = slug_record.project

    if project is None:
        raise Http404("Project not found")

    return project