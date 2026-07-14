from .models import Conversation
from .last_read import ensure_direct_read_state

def get_or_create_conversation(user_a, user_b):
    if user_a.id == user_b.id:
        raise ValueError("Self conversation not allowed")

    user1, user2 = sorted([user_a, user_b], key=lambda u: u.id)

    conversation, _ = Conversation.objects.get_or_create(
        user1=user1,
        user2=user2
    )

    # 🔥 Enforce invariant: both users must have read state
    ensure_direct_read_state(conversation, user1)
    ensure_direct_read_state(conversation, user2)

    return conversation


# def get_or_create_conversation(user_a, user_b):
#     if user_a.id == user_b.id:
#         raise ValueError("Self conversation not allowed")

#     user1, user2 = sorted([user_a, user_b], key=lambda u: u.id)

#     conversation, _ = Conversation.objects.get_or_create(
#         user1=user1,
#         user2=user2
#     )

#     return conversation
# def get_or_create_conversation(user_a,user_b):
#     if user_a.id<user_b.id:
#         user1 , user2=user_a,user_b
#     else:
#         user1 , user2=user_b,user_a
#     conversation,_=Conversation.objects.get_or_create(user1=user1,user2=user2)
#     return conversation