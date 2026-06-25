from datetime import timedelta
from statistics import mean

from django.db.models import Sum
from django.utils import timezone

from planner.models import StudySession, Subject, Topic

REASON_LABELS = {
    'due_review': 'Due review',
    'weak_topic': 'Weak topic',
    'neglected': 'Neglected',
    'balance': 'Balance',
}


def _user_topics(user):
    return Topic.objects.filter(subject__user=user).select_related('subject')


def get_due_topics(user, today=None):
    today = today or timezone.localdate()
    return list(
        _user_topics(user)
        .filter(next_review_date__lte=today)
        .order_by('next_review_date', 'title')
    )


def get_weak_topics(user, threshold=3, session_count=3):
    topics = []
    for topic in _user_topics(user):
        recent_scores = list(
            StudySession.objects.filter(user=user, topic=topic)
            .order_by('-date', '-id')
            .values_list('confidence_score', flat=True)[:session_count]
        )
        if recent_scores and mean(recent_scores) < threshold:
            topics.append(topic)
    return topics


def get_neglected_topics(user, days=7, today=None):
    today = today or timezone.localdate()
    cutoff = today - timedelta(days=days)
    return list(
        _user_topics(user)
        .filter(
            models_q_last_studied_before(cutoff),
        )
        .order_by('last_studied_at', 'title')
    )


def models_q_last_studied_before(cutoff):
    from django.db.models import Q
    return Q(last_studied_at__lt=cutoff) | Q(last_studied_at__isnull=True)


def get_heavy_subjects(user, days=3, today=None):
    today = today or timezone.localdate()
    cutoff = today - timedelta(days=days)
    return set(
        Subject.objects.filter(
            user=user,
            topics__sessions__date__gte=cutoff,
        )
        .annotate(total_minutes=Sum('topics__sessions__duration_minutes'))
        .order_by('-total_minutes')
        .values_list('id', flat=True)[:2]
    )


def get_todays_plan(user, available_minutes, today=None):
    today = today or timezone.localdate()
    if available_minutes <= 0:
        return []

    heavy_subjects = get_heavy_subjects(user, today=today)
    seen_ids = set()
    plan = []
    total_minutes = 0

    def add_topic(topic, reason):
        nonlocal total_minutes
        if topic.id in seen_ids:
            return
        if topic.subject_id in heavy_subjects and reason not in ('due_review',):
            return
        if total_minutes + topic.estimated_minutes > available_minutes:
            return
        seen_ids.add(topic.id)
        plan.append({
            'topic': topic,
            'reason': reason,
            'reason_label': REASON_LABELS.get(reason, reason),
        })
        total_minutes += topic.estimated_minutes

    for topic in get_due_topics(user, today=today):
        add_topic(topic, 'due_review')

    for topic in get_weak_topics(user):
        add_topic(topic, 'weak_topic')

    for topic in get_neglected_topics(user, today=today):
        add_topic(topic, 'neglected')

    remaining = (
        _user_topics(user)
        .exclude(id__in=seen_ids)
        .order_by('last_studied_at', 'title')
    )
    for topic in remaining:
        add_topic(topic, 'balance')

    return plan


def get_hours_per_subject(user, days=30, today=None):
    today = today or timezone.localdate()
    cutoff = today - timedelta(days=days)
    subjects = Subject.objects.filter(user=user).order_by('name')
    data = []
    for subject in subjects:
        total = (
            StudySession.objects.filter(
                user=user,
                topic__subject=subject,
                date__gte=cutoff,
            ).aggregate(total=Sum('duration_minutes'))['total']
            or 0
        )
        data.append({
            'name': subject.name,
            'color': subject.color,
            'hours': round(total / 60, 1),
        })
    return data


def get_total_study_minutes(user, days=7, today=None):
    today = today or timezone.localdate()
    cutoff = today - timedelta(days=days)
    total = (
        StudySession.objects.filter(user=user, date__gte=cutoff)
        .aggregate(total=Sum('duration_minutes'))['total']
        or 0
    )
    return total


def get_study_streak(user, today=None):
    today = today or timezone.localdate()
    study_dates = set(
        StudySession.objects.filter(user=user)
        .values_list('date', flat=True)
        .distinct()
    )
    if not study_dates:
        return 0

    if today in study_dates:
        check_date = today
    elif (today - timedelta(days=1)) in study_dates:
        check_date = today - timedelta(days=1)
    else:
        return 0

    streak = 0
    while check_date in study_dates:
        streak += 1
        check_date -= timedelta(days=1)
    return streak
