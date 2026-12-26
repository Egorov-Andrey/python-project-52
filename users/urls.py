from django.urls import path

from users import views

urlpatterns = [
    path('', views.UserListView.as_view(), name='users'),
    path('create/', views.CustomRegisterView.as_view(), name='user_create'),
    path('<int:pk>/update/', views.CustomUpdateView.as_view(), name='user_update'),
    path('<int:pk>/delete/', views.UserDeleteView.as_view(), name='user_delete'),
]
