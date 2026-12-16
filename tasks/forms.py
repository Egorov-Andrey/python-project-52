from django import forms
from django.contrib.auth.models import User

from .models import Label, Task

CHOICES_CLASS = 'w-full border border-gray-300 rounded px-3 py-2 text-sm focus:outline-none focus:ring-1 focus:ring-blue-500 focus:border-blue-500'


class UserChoiceField(forms.ModelChoiceField):
    def label_from_instance(self, obj):
        full_name = f"{obj.first_name} {obj.last_name}".strip()
        return full_name or obj.username


class TaskForm(forms.ModelForm):
    executor = UserChoiceField(
        queryset=User.objects.filter(is_active=True),
        required=False,
        empty_label='Выберите исполнителя',
        widget=forms.Select(attrs={'class': CHOICES_CLASS}),
    )
    class Meta:
        model = Task
        fields = ['name', 'description', 'status', 'executor', 'labels']
        widgets = {
            'name': forms.TextInput(attrs={
                'class': 'w-full border border-gray-300 rounded px-3 py-2 text-sm focus:outline-none focus:ring-1 focus:ring-blue-500 focus:border-blue-500',
                'placeholder': 'Название задачи',
            }),
            'description': forms.Textarea(attrs={
                'class': 'w-full border border-gray-300 rounded px-3 py-2 text-sm focus:outline-none focus:ring-1 focus:ring-blue-500 focus:border-blue-500',
                'rows': 4,
                'placeholder': 'Описание задачи',
            }),
            'status': forms.Select(attrs={
                'class': 'w-full border border-gray-300 rounded px-3 py-2 text-sm focus:outline-none focus:ring-1 focus:ring-blue-500 focus:border-blue-500',
            }),
            'executor': forms.Select(attrs={
                'class': 'w-full border border-gray-300 rounded px-3 py-2 text-sm focus:outline-none focus:ring-1 focus:ring-blue-500 focus:border-blue-500',
            }),
            'labels': forms.SelectMultiple(attrs={
                'class': 'w-full border border-gray-300 rounded px-3 py-2 text-sm focus:outline-none focus:ring-1 focus:ring-blue-500 focus:border-blue-500',
                'size': 5,
            }),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)

        self.fields['executor'].queryset = User.objects.filter(is_active=True)
        self.fields['labels'].queryset = Label.objects.all()
        self.fields['executor'].empty_label = 'Выберите исполнителя'
        
