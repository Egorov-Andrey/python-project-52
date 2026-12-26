from django.contrib import messages
from django.contrib.auth import get_user_model
from django.contrib.auth.mixins import LoginRequiredMixin
from django.contrib.messages.views import SuccessMessageMixin
from django.shortcuts import redirect
from django.urls import reverse_lazy
from django.views.generic import (
    CreateView,
    DeleteView,
    DetailView,
    ListView,
    UpdateView,
)

from .filter import TaskFilter
from .forms import TaskForm
from .models import Task

User = get_user_model()


class TaskListView(LoginRequiredMixin, ListView):
    template_name = 'tasks/list.html'
    context_object_name = 'tasks'
    login_url = 'login'
    filterset_class = TaskFilter
    
    def get_queryset(self):
        queryset = Task.objects.select_related('status', 'author', 'executor')
        self.filterset = TaskFilter(
            self.request.GET,
            queryset=queryset,
            request=self.request,
        )
        return self.filterset.qs

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['filter'] = self.filterset
        return context


class TaskDetailView(LoginRequiredMixin, DetailView):
    model = Task
    template_name = 'tasks/detail.html'
    context_object_name = 'task'
    login_url = 'login'


class TaskCreateView(LoginRequiredMixin, SuccessMessageMixin, CreateView):
    model = Task
    form_class = TaskForm
    template_name = 'tasks/form.html'
    success_url = reverse_lazy('tasks')
    success_message = "Задача успешно создана"
    login_url = 'login'
    
    def form_valid(self, form):
        form.instance.author = self.request.user
        return super().form_valid(form)


class TaskUpdateView(LoginRequiredMixin, SuccessMessageMixin, UpdateView):
    model = Task
    form_class = TaskForm
    template_name = 'tasks/form.html'
    success_url = reverse_lazy('tasks')
    success_message = "Задача успешно изменена"
    login_url = 'login'


class TaskDeleteView(LoginRequiredMixin, SuccessMessageMixin, DeleteView):
    model = Task
    template_name = 'tasks/delete.html'
    success_url = reverse_lazy('tasks')
    success_message = "Задача успешно удалена"
    login_url = 'login'

    def dispatch(self, request, *args, **kwargs):
        if not request.user.is_authenticated:
            return self.handle_no_permission()
        self.object = self.get_object()
        if request.user != self.object.author:
            messages.error(request, "Задачу может удалить только ее автор")
            return redirect('tasks')
        return super().dispatch(request, *args, **kwargs)

