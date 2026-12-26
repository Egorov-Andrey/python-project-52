import django_filters
from django import forms
from django.contrib.auth import get_user_model

from .models import Label, Status, Task

User = get_user_model()

SELECT_CLASSES = ('border border-gray-300 rounded px-3 py-1.5 text-sm '
                  'focus:outline-none focus:ring-1 focus:ring-blue-500 '
                  'focus:border-blue-500 min-w-[180px]')


class TaskFilter(django_filters.FilterSet):
    status = django_filters.ModelChoiceFilter(
        queryset=Status.objects.all(),
        empty_label='Не выбрано',
        widget=forms.Select(attrs={'class': ' '.join(SELECT_CLASSES)}),
    )
    executor = django_filters.ModelChoiceFilter(
        queryset=User.objects.all(),
        empty_label='Не выбрано',
        widget=forms.Select(attrs={'class': ' '.join(SELECT_CLASSES)}),
    )
    label = django_filters.ModelChoiceFilter(
        field_name='labels',
        queryset=Label.objects.all(),
        empty_label='Не выбрано',
        widget=forms.Select(attrs={'class': ' '.join(SELECT_CLASSES)}),
    )
    own_tasks = django_filters.BooleanFilter(
        method='filter_own_tasks',
        widget=forms.CheckboxInput(),
    )

    class Meta:
        model = Task
        fields = ['status', 'executor', 'label']

    def filter_own_tasks(self, queryset, name, value):
        if value:
            return queryset.filter(author=self.request.user)
        return queryset