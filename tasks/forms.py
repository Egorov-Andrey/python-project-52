from django import forms

from .models import Task


class TaskForm(forms.ModelForm):
    class Meta:
        model = Task
        fields = ['name', 'description', 'status', 'executor', "labels",]
        widgets = {
            'status': forms.Select(attrs={
                'class': ('w-full border border-gray-300 rounded px-3 py-2 text-sm '
                          'focus:outline-none focus:ring-1 focus:ring-blue-500 '
                          'focus:border-blue-500'),
            }),
        }

        widgets = {
            'labels': forms.SelectMultiple(attrs={
                'class': ('w-full border border-gray-300 rounded px-3 py-2 text-sm '
                          'focus:outline-none focus:ring-1 focus:ring-blue-500 '
                          'focus:border-blue-500'),
                'multiple': True,
                'size': 5,
            }),
        }

