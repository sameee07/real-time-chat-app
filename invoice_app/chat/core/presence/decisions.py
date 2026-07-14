from chat.core.presence.services import (
    is_user_online,
    get_user_active_chat,
)


# def should_send_notification(
#     user_id: int,
#     incoming_type: str,   # "direct" | "group"
#     incoming_id: int      # conversation_id | group_id
# ) -> bool:
#     """
#     Returns True if user should be notified.
#     """

#     # 1️⃣ User offline → always notify
#     if not is_user_online(user_id):
#         return True

#     # 2️⃣ User online but no active chat → notify
#     active = get_user_active_chat(user_id)
#     if not active:
#         return True

#     # 3️⃣ User is viewing the SAME chat → do NOT notify
#     if (
#         active["type"] == incoming_type
#         and active["id"] == incoming_id
#     ):
#         return False

#     # 4️⃣ Any other case → notify
#     return True

def should_send_notification(
    user_id: int,
    incoming_type: str,   # "direct" | "group"
    incoming_id: int      # conversation_id | group_id
) -> bool:
    """
    Firebase-only notification decision.
    """

    active = get_user_active_chat(user_id)

    # 1️⃣ No active chat → notify
    if not active:
        return True

    # 2️⃣ Same chat open → do NOT notify
    if (
        active["type"] == incoming_type
        and active["id"] == incoming_id
    ):
        return False

    # 3️⃣ Different chat open → notify
    return True
