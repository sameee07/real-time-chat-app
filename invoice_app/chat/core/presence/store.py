from django.core.cache import cache
from django.utils import timezone

KEY = "presence:user:{user_id}"

ACTIVE_CHAT_KEY = "presence:active_chat:{user_id}"

def _key(user_id):
    return KEY.format(user_id=user_id)


def increment_connection(user_id):
    data = cache.get(_key(user_id)) or {
        "connections": 0,
        "last_seen": None,
    }

    data["connections"] += 1
    cache.set(_key(user_id), data, timeout=None)


def decrement_connection(user_id):
    data = cache.get(_key(user_id))
    if not data:
        return

    data["connections"] = max(0, data["connections"] - 1)
    data["last_seen"] = timezone.now().isoformat()
    cache.set(_key(user_id), data, timeout=None)


def is_online(user_id) -> bool:
    data = cache.get(_key(user_id))
    return bool(data and data.get("connections", 0) > 0)

def _active_chat_key(user_id):
    return ACTIVE_CHAT_KEY.format(user_id=user_id)


def set_active_chat(user_id, chat_type, chat_id):
    """
    chat_type: "direct" | "group"
    chat_id: conversation_id | group_id
    """
    cache.set(
        _active_chat_key(user_id),
        {
            "type": chat_type,
            "id": chat_id,
        },
        timeout=60, #None,
    )


def clear_active_chat(user_id):
    cache.delete(_active_chat_key(user_id))


def get_active_chat(user_id):
    return cache.get(_active_chat_key(user_id))