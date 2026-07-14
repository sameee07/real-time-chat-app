from rest_framework.views import APIView
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response

from chat.core.presence.services import (
    mark_chat_active,
    mark_chat_inactive,
)


class ActiveChatView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request):
        chat_type = request.data.get("type")
        chat_id = request.data.get("id")

        if chat_type not in ("direct", "group") or not chat_id:
            return Response(
                {"error": "Invalid payload"},
                status=400
            )

        mark_chat_active(request.user.id, chat_type, chat_id)
        return Response({"status": "active"})


class LeaveChatView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request):
        mark_chat_inactive(request.user.id)
        return Response({"status": "inactive"})
