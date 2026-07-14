from django.urls import path
from .consumers1 import ChatConsumer ,GroupChatConsumer, UserNotificationConsumer
from .consumer import UnifiedConsumer
websocket_urlpatterns = [
    path('ws/chat/<int:user_id>/', ChatConsumer.as_asgi()),
    path("ws/groups/<int:group_id>/", GroupChatConsumer.as_asgi()),
    path("ws/user/", UserNotificationConsumer.as_asgi()),
    path("ws/app/", UnifiedConsumer.as_asgi()),
]
