from django.contrib import admin

from .models import StudySession, Subject, Topic


class TopicInline(admin.TabularInline):
    model = Topic
    extra = 1


@admin.register(Subject)
class SubjectAdmin(admin.ModelAdmin):
    list_display = ['name', 'user', 'color', 'created_at']
    list_filter = ['user']
    inlines = [TopicInline]


@admin.register(Topic)
class TopicAdmin(admin.ModelAdmin):
    list_display = [
        'title',
        'subject',
        'estimated_minutes',
        'difficulty',
        'next_review_date',
    ]
    list_filter = ['subject__user', 'subject']


@admin.register(StudySession)
class StudySessionAdmin(admin.ModelAdmin):
    list_display = ['topic', 'user', 'date', 'duration_minutes', 'confidence_score']
    list_filter = ['user', 'date']
