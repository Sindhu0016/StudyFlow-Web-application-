from datetime import timedelta

from django.db.models.signals import post_save
from django.dispatch import receiver
from django.utils import timezone

from .models import StudySession


@receiver(post_save, sender=StudySession)
def update_topic_spaced_repetition(sender, instance, created, **kwargs):
    if not created:
        return

    topic = instance.topic
    score = instance.confidence_score
    today = instance.date

    if score < 3:
        topic.review_interval_days = 1
        topic.ease_factor = max(1.3, topic.ease_factor - 0.2)
    else:
        topic.review_interval_days = max(
            1,
            round(topic.review_interval_days * topic.ease_factor),
        )
        topic.ease_factor = min(2.5, topic.ease_factor + 0.1)

    topic.last_studied_at = today
    topic.next_review_date = today + timedelta(days=topic.review_interval_days)
    topic.save(
        update_fields=[
            'review_interval_days',
            'ease_factor',
            'last_studied_at',
            'next_review_date',
        ]
    )
