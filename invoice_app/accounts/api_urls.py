# accounts/api_urls.py

from django.urls import path
from . import api_views
from rest_framework_simplejwt.views import TokenRefreshView
urlpatterns = [
    path("login/", api_views.login_api),
    path("logout/", api_views.logout_api),
    path("me/", api_views.me_api),
    path("token/refresh/", TokenRefreshView.as_view(), name="token_refresh"),
    path("register/", api_views.registerAPI),
]
