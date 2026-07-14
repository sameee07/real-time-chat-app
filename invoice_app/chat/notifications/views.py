from rest_framework.views import APIView
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework import status

from chat.models import DeviceToken


class RegisterDeviceTokenView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request):
        token = request.data.get("token")

        if not token:
            return Response(
                {"detail": "token is required"},
                status=status.HTTP_400_BAD_REQUEST,
            )

        DeviceToken.objects.update_or_create(
            token=token,
            defaults={"user": request.user},
        )

        return Response(
            {"detail": "FCM token saved"},
            status=status.HTTP_200_OK,
        )
