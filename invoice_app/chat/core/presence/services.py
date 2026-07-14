from .store import increment_connection, decrement_connection, is_online
from .store import set_active_chat, clear_active_chat, get_active_chat

def mark_user_connected(user_id):
    increment_connection(user_id)


def mark_user_disconnected(user_id):
    decrement_connection(user_id)


def is_user_online(user_id) -> bool:
    return is_online(user_id)



def mark_chat_active(user_id, chat_type, chat_id):
    set_active_chat(user_id, chat_type, chat_id)


def mark_chat_inactive(user_id):
    clear_active_chat(user_id)


def get_user_active_chat(user_id):
    return get_active_chat(user_id)