from .models import ConversationReadState,GroupReadState
def ensure_direct_read_state(conversation, user):
    ConversationReadState.objects.get_or_create(
        conversation=conversation,
        user=user
    )

def ensure_group_read_state(group, user):
    GroupReadState.objects.get_or_create(
        group=group,
        user=user
    )
