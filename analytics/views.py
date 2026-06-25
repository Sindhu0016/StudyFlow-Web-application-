import json

from django.contrib.auth.mixins import LoginRequiredMixin
from django.views.generic import TemplateView

from recommendations.engine import (
    get_due_topics,
    get_hours_per_subject,
    get_study_streak,
    get_todays_plan,
    get_total_study_minutes,
    get_weak_topics,
)


class DashboardView(LoginRequiredMixin, TemplateView):
    template_name = 'analytics/dashboard.html'

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        user = self.request.user
        available_minutes = 60

        if self.request.method == 'GET' and self.request.GET.get('available_minutes'):
            try:
                available_minutes = max(15, int(self.request.GET['available_minutes']))
            except (TypeError, ValueError):
                available_minutes = 60

        hours_data = get_hours_per_subject(user)
        context.update({
            'available_minutes': available_minutes,
            'todays_plan': get_todays_plan(user, available_minutes),
            'due_topics': get_due_topics(user),
            'weak_topics': get_weak_topics(user),
            'streak': get_study_streak(user),
            'minutes_last_7_days': get_total_study_minutes(user, days=7),
            'minutes_last_30_days': get_total_study_minutes(user, days=30),
            'chart_labels': json.dumps([item['name'] for item in hours_data]),
            'chart_data': json.dumps([item['hours'] for item in hours_data]),
            'chart_colors': json.dumps([item['color'] for item in hours_data]),
        })
        return context

    def get(self, request, *args, **kwargs):
        context = self.get_context_data(**kwargs)
        return self.render_to_response(context)

    def post(self, request, *args, **kwargs):
        context = self.get_context_data(**kwargs)
        try:
            context['available_minutes'] = max(15, int(request.POST.get('available_minutes', 60)))
        except (TypeError, ValueError):
            context['available_minutes'] = 60
        from recommendations.engine import get_todays_plan
        context['todays_plan'] = get_todays_plan(request.user, context['available_minutes'])
        return self.render_to_response(context)
