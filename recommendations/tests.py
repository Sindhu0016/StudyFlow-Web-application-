from datetime import date, timedelta

from django.contrib.auth.models import User
from django.test import TestCase
from django.urls import reverse

from planner.models import StudySession, Subject, Topic
from recommendations.engine import (
    get_due_topics,
    get_study_streak,
    get_todays_plan,
    get_weak_topics,
)


class RecommendationEngineTests(TestCase):
    def setUp(self):
        self.user = User.objects.create_user(username='student', password='pass12345')
        self.subject = Subject.objects.create(user=self.user, name='Math', color='#0d6efd')
        self.topic_due = Topic.objects.create(
            subject=self.subject,
            title='Algebra',
            estimated_minutes=30,
            next_review_date=date.today(),
        )
        self.topic_weak = Topic.objects.create(
            subject=self.subject,
            title='Calculus',
            estimated_minutes=45,
        )
        self.other_user = User.objects.create_user(username='other', password='pass12345')
        self.other_subject = Subject.objects.create(user=self.other_user, name='History')

    def test_due_reviews_ranked_first(self):
        plan = get_todays_plan(self.user, available_minutes=120, today=date.today())
        self.assertTrue(plan)
        self.assertEqual(plan[0]['topic'], self.topic_due)
        self.assertEqual(plan[0]['reason'], 'due_review')

    def test_weak_topics_included_when_slots_remain(self):
        for score in [1, 2, 1]:
            StudySession.objects.create(
                user=self.user,
                topic=self.topic_weak,
                duration_minutes=30,
                date=date.today(),
                confidence_score=score,
            )
        weak = get_weak_topics(self.user)
        self.assertIn(self.topic_weak, weak)

    def test_spaced_repetition_resets_on_low_score(self):
        topic = Topic.objects.create(
            subject=self.subject,
            title='Geometry',
            review_interval_days=5,
            ease_factor=2.0,
        )
        StudySession.objects.create(
            user=self.user,
            topic=topic,
            duration_minutes=30,
            date=date.today(),
            confidence_score=2,
        )
        topic.refresh_from_db()
        self.assertEqual(topic.review_interval_days, 1)
        self.assertEqual(topic.next_review_date, date.today() + timedelta(days=1))
        self.assertLess(topic.ease_factor, 2.0)

    def test_spaced_repetition_extends_on_high_score(self):
        topic = Topic.objects.create(
            subject=self.subject,
            title='Trigonometry',
            review_interval_days=2,
            ease_factor=2.0,
        )
        StudySession.objects.create(
            user=self.user,
            topic=topic,
            duration_minutes=30,
            date=date.today(),
            confidence_score=4,
        )
        topic.refresh_from_db()
        self.assertGreater(topic.review_interval_days, 2)
        self.assertGreater(topic.next_review_date, date.today())

    def test_due_topics_scoped_to_user(self):
        other_topic = Topic.objects.create(
            subject=self.other_subject,
            title='WWII',
            next_review_date=date.today() - timedelta(days=1),
        )
        due = get_due_topics(self.user, today=date.today())
        self.assertNotIn(other_topic, due)

    def test_study_streak_counts_consecutive_days(self):
        StudySession.objects.create(
            user=self.user,
            topic=self.topic_due,
            duration_minutes=30,
            date=date.today(),
            confidence_score=4,
        )
        StudySession.objects.create(
            user=self.user,
            topic=self.topic_due,
            duration_minutes=30,
            date=date.today() - timedelta(days=1),
            confidence_score=4,
        )
        self.assertEqual(get_study_streak(self.user, today=date.today()), 2)


class PlannerViewTests(TestCase):
    def setUp(self):
        self.user = User.objects.create_user(username='student', password='pass12345')
        self.other = User.objects.create_user(username='other', password='pass12345')
        self.subject = Subject.objects.create(user=self.user, name='Physics', color='#198754')

    def test_dashboard_requires_login(self):
        response = self.client.get(reverse('analytics:dashboard'))
        self.assertEqual(response.status_code, 302)
        self.assertIn('/accounts/login/', response.url)

    def test_user_cannot_access_other_users_subject(self):
        self.client.login(username='other', password='pass12345')
        response = self.client.get(reverse('planner:subject_detail', kwargs={'pk': self.subject.pk}))
        self.assertEqual(response.status_code, 404)

    def test_authenticated_user_sees_dashboard(self):
        self.client.login(username='student', password='pass12345')
        response = self.client.get(reverse('analytics:dashboard'))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'Dashboard')

    def test_session_list_filter_by_subject(self):
        topic = Topic.objects.create(subject=self.subject, title='Motion')
        StudySession.objects.create(
            user=self.user,
            topic=topic,
            duration_minutes=45,
            date=date.today(),
            confidence_score=4,
        )
        self.client.login(username='student', password='pass12345')
        response = self.client.get(
            reverse('planner:session_list'),
            {'subject': self.subject.pk},
        )
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'Motion')
