from django.urls import path
from .views import ActiveChatView, LeaveChatView

urlpatterns = [
    path("active-chat", ActiveChatView.as_view()),
    path("leave-chat", LeaveChatView.as_view()),
]
