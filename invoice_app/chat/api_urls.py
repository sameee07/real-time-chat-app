from django.urls import path
from . import api_views

urlpatterns = [
    path("users/", api_views.chat_users_api),
     path("users/<int:user_id>/messages/", api_views.user_messages_api),
     path(
        "users/<int:user_id>/messages/send/",
        api_views.send_user_message_api
    ),
    path("groups/", api_views.groups_api),
    path("groups/<int:group_id>", api_views.group_detail),
    
    path(
        "groups/<int:group_id>/messages/",
        api_views.group_messages_api
    ),
    path(
        "groups/<int:group_id>/messages/send/",
        api_views.send_group_message_api
    ),
    path(
        "groups/<int:group_id>/messages/<int:message_id>/status/",
        api_views.group_message_status_api
    ),
    path(
        "groups/<int:group_id>/messages/<int:message_id>/seen/",
        api_views.mark_group_message_seen_api
    ),
    path("conversations/", api_views.conversation_list_api),
]
