from django.conf import settings
from django.core.validators import MaxValueValidator, MinValueValidator
from django.db import models


class Subject(models.Model):
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='subjects',
    )
    name = models.CharField(max_length=100)
    color = models.CharField(max_length=7, default='#0d6efd')
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['name']
        unique_together = [['user', 'name']]

    def __str__(self):
        return self.name


class Topic(models.Model):
    subject = models.ForeignKey(
        Subject,
        on_delete=models.CASCADE,
        related_name='topics',
    )
    title = models.CharField(max_length=200)
    estimated_minutes = models.PositiveIntegerField(default=30)
    difficulty = models.PositiveSmallIntegerField(
        default=3,
        validators=[MinValueValidator(1), MaxValueValidator(5)],
    )
    last_studied_at = models.DateField(null=True, blank=True)
    next_review_date = models.DateField(null=True, blank=True)
    ease_factor = models.FloatField(default=2.5)
    review_interval_days = models.PositiveIntegerField(default=1)

    class Meta:
        ordering = ['title']

    def __str__(self):
        return self.title

    @property
    def is_due_for_review(self):
        if self.next_review_date is None:
            return False
        from django.utils import timezone
        return self.next_review_date <= timezone.localdate()


class StudySession(models.Model):
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='study_sessions',
    )
    topic = models.ForeignKey(
        Topic,
        on_delete=models.CASCADE,
        related_name='sessions',
    )
    duration_minutes = models.PositiveIntegerField()
    date = models.DateField()
    notes = models.TextField(blank=True)
    confidence_score = models.PositiveSmallIntegerField(
        validators=[MinValueValidator(1), MaxValueValidator(5)],
    )

    class Meta:
        ordering = ['-date', '-id']

    def __str__(self):
        return f'{self.topic.title} on {self.date}'
