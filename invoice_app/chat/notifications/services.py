from chat.models import Notification


def create_notification(
    *,
    user_id: int,
    notif_type: str,
    ref_id: int,
    payload: dict,
) -> Notification:
    """
    PURE DB function (sync).
    Called via database_sync_to_async from consumers.
    """
    return Notification.objects.create(
        user_id=user_id,
        notif_type=notif_type,
        ref_id=ref_id,
        payload=payload,
    )
