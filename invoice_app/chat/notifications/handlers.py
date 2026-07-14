from django.utils import timezone
from chat.models import Notification, DeviceToken
from chat.notifications.firebase import send_push


def handle_notification(notification_id: int):
    try:
        notification = Notification.objects.select_related("user").get(
            id=notification_id
        )

        tokens = DeviceToken.objects.filter(user=notification.user)

        if not tokens.exists():
            notification.status = "failed"
            notification.error = "No device tokens found"
            notification.save(update_fields=["status", "error"])
            return

        payload = notification.payload or {}

        title = "New Message"
        body = payload.get("message", "You have a new notification")

        for device in tokens:
            send_push(
                token=device.token,
                title=title,
                body=body,
                data={
                    "notif_type": notification.notif_type,
                    "ref_id": str(notification.ref_id),
                },
            )

        notification.status = "sent"
        notification.sent_at = timezone.now()
        notification.save(update_fields=["status", "sent_at"])

    except Exception as exc:
        Notification.objects.filter(id=notification_id).update(
            status="failed",
            error=str(exc),
        )

# from django.utils import timezone
# from channels.layers import get_channel_layer
# from asgiref.sync import async_to_sync

# from chat.models import Notification, DeviceToken
# from chat.notifications.firebase import send_push


# def handle_notification(notification_id: int):
#     try:
#         notification = Notification.objects.select_related("user").get(
#             id=notification_id
#         )

#         user = notification.user

#         # 1️⃣ Try WebSocket first
#         channel_layer = get_channel_layer()
#         group_name = f"user_{user.id}"

#         try:
#             async_to_sync(channel_layer.group_send)(
#                 group_name,
#                 {
#                     "type": "push.notification",
#                     "notification": {
#                         "id": notification.id,
#                         "notif_type": notification.notif_type,
#                         "payload": notification.payload,
#                     },
#                 },
#             )

#             notification.status = "sent"
#             notification.sent_at = timezone.now()
#             notification.save(update_fields=["status", "sent_at"])
#             return

#         except Exception:
#             pass  # fallback to FCM

#         # 2️⃣ Firebase fallback
#         tokens = DeviceToken.objects.filter(user=user)

#         if not tokens.exists():
#             notification.status = "failed"
#             notification.error = "No device tokens found"
#             notification.save(update_fields=["status", "error"])
#             return

#         payload = notification.payload or {}
#         title = "New Message"
#         body = payload.get("message", "You have a new notification")

#         for device in tokens:
#             send_push(
#                 token=device.token,
#                 title=title,
#                 body=body,
#                 data={
#                     "notif_type": notification.notif_type,
#                     "ref_id": str(notification.ref_id),
#                 },
#             )

#         notification.status = "sent"
#         notification.sent_at = timezone.now()
#         notification.save(update_fields=["status", "sent_at"])

#     except Exception as exc:
#         Notification.objects.filter(id=notification_id).update(
#             status="failed",
#             error=str(exc),
#         )
