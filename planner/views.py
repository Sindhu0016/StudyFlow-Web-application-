from django.contrib.auth.mixins import LoginRequiredMixin
from django.contrib.messages.views import SuccessMessageMixin
from django.shortcuts import get_object_or_404
from django.urls import reverse, reverse_lazy
from django.views.generic import (
    CreateView,
    DeleteView,
    DetailView,
    ListView,
    UpdateView,
)

from .forms import SessionFilterForm, StudySessionForm, SubjectForm, TopicForm
from .models import StudySession, Subject, Topic


class UserOwnedMixin(LoginRequiredMixin):
    def get_queryset(self):
        return super().get_queryset().filter(user=self.request.user)


class SubjectOwnedMixin(LoginRequiredMixin):
    def get_subject(self):
        return get_object_or_404(Subject, pk=self.kwargs['pk'], user=self.request.user)

    def get_queryset(self):
        return super().get_queryset().filter(subject__user=self.request.user)


class TopicOwnedMixin(LoginRequiredMixin):
    def get_topic(self):
        return get_object_or_404(
            Topic,
            pk=self.kwargs['pk'],
            subject__user=self.request.user,
        )


class SubjectListView(UserOwnedMixin, ListView):
    model = Subject
    template_name = 'planner/subject_list.html'
    context_object_name = 'subjects'


class SubjectCreateView(UserOwnedMixin, SuccessMessageMixin, CreateView):
    model = Subject
    form_class = SubjectForm
    template_name = 'planner/subject_form.html'
    success_url = reverse_lazy('planner:subject_list')
    success_message = 'Subject created successfully.'

    def form_valid(self, form):
        form.instance.user = self.request.user
        return super().form_valid(form)


class SubjectDetailView(UserOwnedMixin, DetailView):
    model = Subject
    template_name = 'planner/subject_detail.html'
    context_object_name = 'subject'

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['topics'] = self.object.topics.all()
        return context


class SubjectUpdateView(UserOwnedMixin, SuccessMessageMixin, UpdateView):
    model = Subject
    form_class = SubjectForm
    template_name = 'planner/subject_form.html'
    success_url = reverse_lazy('planner:subject_list')
    success_message = 'Subject updated successfully.'


class SubjectDeleteView(UserOwnedMixin, DeleteView):
    model = Subject
    template_name = 'planner/subject_confirm_delete.html'
    success_url = reverse_lazy('planner:subject_list')


class TopicCreateView(SubjectOwnedMixin, SuccessMessageMixin, CreateView):
    model = Topic
    form_class = TopicForm
    template_name = 'planner/topic_form.html'
    success_message = 'Topic created successfully.'

    def dispatch(self, request, *args, **kwargs):
        self.subject = self.get_subject()
        return super().dispatch(request, *args, **kwargs)

    def form_valid(self, form):
        form.instance.subject = self.subject
        return super().form_valid(form)

    def get_success_url(self):
        return reverse('planner:subject_detail', kwargs={'pk': self.subject.pk})


class TopicUpdateView(TopicOwnedMixin, SuccessMessageMixin, UpdateView):
    model = Topic
    form_class = TopicForm
    template_name = 'planner/topic_form.html'
    success_message = 'Topic updated successfully.'

    def get_object(self, queryset=None):
        return self.get_topic()

    def get_success_url(self):
        return reverse('planner:subject_detail', kwargs={'pk': self.object.subject_id})


class TopicDeleteView(TopicOwnedMixin, DeleteView):
    model = Topic
    template_name = 'planner/topic_confirm_delete.html'

    def get_object(self, queryset=None):
        return self.get_topic()

    def get_success_url(self):
        return reverse('planner:subject_detail', kwargs={'pk': self.object.subject_id})


class StudySessionCreateView(LoginRequiredMixin, SuccessMessageMixin, CreateView):
    model = StudySession
    form_class = StudySessionForm
    template_name = 'planner/session_form.html'
    success_url = reverse_lazy('planner:session_list')
    success_message = 'Study session logged successfully.'

    def get_form_kwargs(self):
        kwargs = super().get_form_kwargs()
        kwargs['user'] = self.request.user
        return kwargs

    def form_valid(self, form):
        form.instance.user = self.request.user
        return super().form_valid(form)


class StudySessionListView(LoginRequiredMixin, ListView):
    model = StudySession
    template_name = 'planner/session_list.html'
    context_object_name = 'sessions'
    paginate_by = 20

    def get_queryset(self):
        queryset = StudySession.objects.filter(
            user=self.request.user,
        ).select_related('topic', 'topic__subject')

        self.filter_form = SessionFilterForm(
            data=self.request.GET or None,
            user=self.request.user,
        )
        if self.filter_form.is_valid():
            subject = self.filter_form.cleaned_data.get('subject')
            date_from = self.filter_form.cleaned_data.get('date_from')
            date_to = self.filter_form.cleaned_data.get('date_to')
            if subject:
                queryset = queryset.filter(topic__subject=subject)
            if date_from:
                queryset = queryset.filter(date__gte=date_from)
            if date_to:
                queryset = queryset.filter(date__lte=date_to)

        return queryset

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['filter_form'] = self.filter_form
        return context
