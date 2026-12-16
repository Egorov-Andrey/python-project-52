from django.contrib import messages
from django.contrib.auth.mixins import LoginRequiredMixin
from django.contrib.auth.models import User
from django.contrib.auth.views import LoginView, LogoutView, redirect_to_login
from django.contrib.messages.views import SuccessMessageMixin
from django.shortcuts import redirect, render
from django.urls import reverse_lazy
from django.views.generic import DeleteView, ListView, UpdateView

from .forms import CustomLoginForm, CustomUserCreationForm, CustomUserUpdateForm

# Create your views here.


class CustomLoginView(SuccessMessageMixin, LoginView):
    form_class = CustomLoginForm
    template_name = 'users/login.html'
    redirect_authenticated_user = True

    def get_success_url(self):
        return reverse_lazy('main')

    def form_valid(self, form):
        messages.success(self.request, "Вы залогинены")
        return super().form_valid(form)


class CustomLogoutView(LogoutView):
    next_page = reverse_lazy('login')
    
    def get_success_url(self):
        messages.success(self.request, "Вы разлогинены")
        return super().get_success_url()


def create_view(request):
    if request.method == 'POST':
        form = CustomUserCreationForm(request.POST)
        if form.is_valid():
            form.save()
            messages.success(request, "Пользователь успешно зарегистрирован")
            return redirect('login')
    else:
        form = CustomUserCreationForm()
    
    return render(request, 'users/register.html', {'form': form})


class CustomUpdateView(SuccessMessageMixin, UpdateView):
    model = User
    form_class = CustomUserUpdateForm
    template_name = 'users/update.html'
    success_message = "Пользователь успешно изменен"

    def dispatch(self, request, *args, **kwargs):
        if not request.user.is_authenticated:
            return redirect_to_login(request.get_full_path())
        obj = self.get_object()
        if request.user == obj or request.user.has_perm('users.change_user'):
            return super().dispatch(request, *args, **kwargs)

        messages.error(request, ("У вас нет прав для изменений"))
        return redirect('main')

    def get_success_url(self):
        return reverse_lazy('main')


class UserDeleteView(LoginRequiredMixin, SuccessMessageMixin, DeleteView):

    model = User
    template_name = 'users/delete.html'
    success_url = reverse_lazy('users')
    success_message = "Пользователь успешно удалён"
    login_url = 'login'

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['user_to_delete'] = self.get_object()
        return context

    def delete(self, request, *args, **kwargs):

        user_to_delete = self.get_object()
        
        if request.user == user_to_delete:
            messages.error(request, "Вы не можете удалить самого себя")
            return redirect('users')
        
        return super().delete(request, *args, **kwargs)


class UserListView(ListView):

    model = User
    template_name = 'users/list.html'
    context_object_name = 'users'
    login_url = 'login'
