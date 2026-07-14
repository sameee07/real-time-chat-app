from django.urls import path
from django.contrib.auth import views as auth_views
from . import views

urlpatterns = [
    path('login/', auth_views.LoginView.as_view(template_name='accounts/login.html'), name='login'),
    path('logout/', views.user_logout, name='user_logout'),
    path('admin-logout/', views.admin_logout, name='admin_logout'),
    path('home/', views.home, name='home'),
]
