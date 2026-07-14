from django.urls import path
from .views import RegisterDeviceTokenView

urlpatterns = [
    path(
        "save-fcm-token/",
        RegisterDeviceTokenView.as_view(),
        name="save-fcm-token",
    ),
]
