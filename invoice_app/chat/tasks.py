

from celery import shared_task
from django.utils import timezone

from chat.models import Notification, DeviceToken
from chat.core.presence.decisions import should_send_notification
from chat.notifications.firebase import send_push
from django.contrib.auth.models import User

@shared_task(bind=True, autoretry_for=(Exception,), retry_backoff=5, retry_kwargs={"max_retries": 3})
def notify_direct_message(
    self,
    sender_id: int,
    receiver_id: int,
    conversation_id: int,
    message: str,
):
    # print("🔥 notify_group_message CALLED", sender_id, receiver_id,conversation_id, message)

    # 1️⃣ Decide if notification is needed
    if not should_send_notification(receiver_id, "direct", conversation_id):
        return
    sender = User.objects.get(id=sender_id)
    sender_name = sender.username

    # 2️⃣ Create notification DB record
    notification = Notification.objects.create(
        user_id=receiver_id,
        notif_type="direct",
        ref_id=conversation_id,
        payload={
            "sender_id": sender_id,
            "sender_name":sender_name,
            "message": message,
        },
    )

    # 3️⃣ Fetch device tokens
    tokens = DeviceToken.objects.filter(user_id=receiver_id)

    if not tokens.exists():
        notification.status = "failed"
        notification.error = "No device tokens"
        notification.save(update_fields=["status", "error"])
        return
    

    # 4️⃣ Send Firebase push
    for device in tokens:
        send_push(
            token=device.token,
            title=f"New message from {sender_name}",
            body=message,
            data={
                "type": "direct",
                "ref_id": str(conversation_id),
                "sender_id": str(sender_id),
                "sender_name": sender_name,
            },
        )

    # 5️⃣ Mark sent
    notification.status = "sent"
    notification.sent_at = timezone.now()
    notification.save(update_fields=["status", "sent_at"])

@shared_task(bind=True, autoretry_for=(Exception,), retry_backoff=5, retry_kwargs={"max_retries": 3})
def notify_group_message(
    self,
    sender_id: int,
    group_id: int,
    message: str,
):
    # print( notify_group_message CALLED", sender_id, group_id, message)

    from chat.models import Group

    group = Group.objects.get(id=group_id)

    for member in group.members.exclude(id=sender_id):
        # 1️⃣ Decision per member
        if not should_send_notification(member.id, "group", group_id):
            continue
        
        sender = User.objects.get(id=sender_id)
        sender_name = sender.username
        # 2️⃣ Create notification
        notification = Notification.objects.create(
            user_id=member.id,
            notif_type="group",
            ref_id=group_id,
            payload={
                "sender_id": sender_id,
                "sender_name": sender_name,
                "group_id": group_id,
                "message": message,
            },
        )

        tokens = DeviceToken.objects.filter(user=member)

        if not tokens.exists():
            notification.status = "failed"
            notification.error = "No device tokens"
            notification.save(update_fields=["status", "error"])
            continue

        # 3️⃣ Firebase push
        for device in tokens:
            send_push(
                token=device.token,
                title=f"New message in {group.name}",
                body=message,
                data={
                    "type": "group",
                    "ref_id": str(group_id),
                    "sender_id": str(sender_id),
                    "sender_name": sender_name,
                },
            )

        notification.status = "sent"
        notification.sent_at = timezone.now()
        notification.save(update_fields=["status", "sent_at"])

@shared_task(bind=True, autoretry_for=(Exception,), retry_backoff=5, retry_kwargs={"max_retries": 3})
def process_notification(self, notification_id: int):
    try:
        notification = Notification.objects.select_related("user").get(
            id=notification_id
        )

        # ⚠️ You must already store token on user profile / device table
        token = getattr(notification.user, "fcm_token", None)

        if not token:
            notification.status = "failed"
            notification.error = "No FCM token"
            notification.save(update_fields=["status", "error"])
            return

        payload = notification.payload

        send_push(
            token=token,
            title="New message",
            body=payload.get("message", ""),
            data={
                "type": notification.notif_type,
                "ref_id": str(notification.ref_id),
            },
        )

        notification.status = "sent"
        notification.sent_at = timezone.now()
        notification.save(update_fields=["status", "sent_at"])

    except Notification.DoesNotExist:
        return