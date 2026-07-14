

from rest_framework.decorators import api_view, permission_classes
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from django.contrib.auth.models import User
from django.shortcuts import get_object_or_404
from .models import Message, Group ,GroupMessage , MessageStatus , ConversationReadState,GroupReadState , Conversation
from django.utils import timezone
from chat.utils import get_or_create_conversation
from channels.layers import get_channel_layer
from asgiref.sync import async_to_sync
from django.db import transaction
from chat.last_read import ensure_direct_read_state , ensure_group_read_state
from django.db.models import Q

@api_view(["GET"])
@permission_classes([IsAuthenticated])
def chat_users_api(request):
    users = User.objects.exclude(id=request.user.id)
    groups = Group.objects.filter(members=request.user)

    return Response({
        "users": [
            {"id": u.id, "username": u.username}
            for u in users
        ],
        "groups": [
            {"id": g.id, "name": g.name}
            for g in groups
        ]
    })

@api_view(["GET"])
@permission_classes([IsAuthenticated])
def user_messages_api(request, user_id):
    other_user = get_object_or_404(User, id=user_id)

    conversation = get_or_create_conversation(request.user, other_user)

    # ensure_direct_read_state(conversation, request.user)

    read_state = ConversationReadState.objects.get(
        conversation=conversation,
        user=request.user
    )

    before = request.GET.get("before")
    limit = min(int(request.GET.get("limit", 20)), 20)

    unread_count = 0
    if not before:
        if read_state.last_read_at is None:
            unread_count = Message.objects.filter(
                conversation=conversation
            ).exclude(sender=request.user).count()
        else:
            unread_count = Message.objects.filter(
                conversation=conversation,
                timestamp__gt=read_state.last_read_at
            ).exclude(sender=request.user).count()

    qs = Message.objects.filter(conversation=conversation)

    if before:
        qs = qs.filter(timestamp__lt=before)

    # messages = (
    #     qs.select_related("sender")
    #       .order_by("-timestamp")[:limit]
    # )
    messages = (
        qs.select_related("sender", "receiver")
        .order_by("-timestamp")[:limit]
    )


    # messages_data = [
    #     {
    #         "id": m.id,
    #         "sender": m.sender.username,
    #         "receiver": m.receiver.username,
    #         "text": m.text,
    #         "timestamp": m.timestamp.isoformat(),
            
    #     }
    #     for m in reversed(messages)
    # ]
    messages_data = []

    for m in reversed(messages):
        # print("DEBUG:", m.id, m.sender_id, m.receiver_id)

        messages_data.append({
            "id": m.id,
            "sender": m.sender.username,
            "receiver": m.receiver.username,
            "text": m.text,
            "timestamp": m.timestamp.isoformat(),
        })

    


    return Response({
        "conversation_id": conversation.id,
        "chat_with": {
            "id": other_user.id,
            "username": other_user.username,
        },
        "messages": messages_data,
        "unread_count": unread_count,
        "has_more": len(messages) == limit,
    })

# @api_view(["GET"])
# @permission_classes([IsAuthenticated])
# def user_messages_api(request, user_id):
#     other_user = User.objects.get(id=user_id)

    
#     conversation = get_or_create_conversation(request.user, other_user)

#     ensure_direct_read_state(conversation, request.user)
#     read_state = ConversationReadState.objects.get(
#     conversation=conversation,
#     user=request.user
# )

#     unread_count = Message.objects.filter(
#         conversation=conversation,
#         timestamp__gt=read_state.last_read_at
#     ).exclude(sender=request.user).count()
#     before = request.GET.get("before")
#     limit = min(int(request.GET.get("limit", 20)), 20)
#     # unread count ONLY on first page
#     unread_count = 0
#     if not before:
#         if read_state.last_read_at is None:
#             unread_count = Message.objects.filter(
#                 conversation=conversation
#             ).exclude(sender=request.user).count()
#         else:
#             unread_count = Message.objects.filter(
#                 conversation=conversation,
#                 timestamp__gt=read_state.last_read_at
#             ).exclude(sender=request.user).count()

#     qs = Message.objects.filter(conversation=conversation)

#     if before:
#         qs = qs.filter(timestamp__lt=before)

    
#     messages = (
#         qs.select_related("sender")
#         .order_by("-timestamp")[:limit]
#     )

    
#     messages_data = [
#         {
#             "id": m.id,
#             "sender": m.sender.username,
#             "receiver": other_user.username,
#             "text": m.text,
#             "timestamp": m.timestamp.isoformat(),
#         }
#         for m in reversed(messages)
#     ]

#     return Response({
#         "conversation_id": conversation.id,
#         "chat_with": {
#             "id": other_user.id,
#             "username": other_user.username,
#         },
#         "messages": messages_data,
#         "unread_count": unread_count,
#         "has_more": len(messages) == limit,
#     })

# @api_view(["POST"])
# @permission_classes([IsAuthenticated])
# def send_user_message_api(request, user_id):
#     text = request.data.get("message", "").strip()
#     if not text:
#         return Response({"error": "Message required"}, status=400)

#     receiver = get_object_or_404(User, id=user_id)

#     msg = Message.objects.create(
#         sender=request.user,
#         receiver=receiver,
#         text=text
#     )

#     return Response({
#         "id": msg.id,
#         "sender": msg.sender.username,
#         "receiver": receiver.username,
#         "text": msg.text,
#         "timestamp": msg.timestamp.isoformat()
#     }, status=201)

@api_view(["POST"])
@permission_classes([IsAuthenticated])
def send_user_message_api(request, user_id):
    text = request.data.get("message", "").strip()
    if not text:
        return Response({"error": "Message required"}, status=400)

    receiver = get_object_or_404(User, id=user_id)

    conversation = get_or_create_conversation(request.user, receiver)

    msg = Message.objects.create(
        conversation=conversation,
        sender=request.user,
        receiver=receiver,
        text=text
    )

    return Response({
        "id": msg.id,
        "conversation_id": conversation.id,
        "sender": msg.sender.username,
        "receiver": receiver.username,
        "text": msg.text,
        "timestamp": msg.timestamp.isoformat()
    }, status=201)

@api_view(["GET", "POST"])
@permission_classes([IsAuthenticated])
def groups_api(request):
    """
    GET  → List groups of current user
    POST → Create new group
    """

    # =====================
    # GET: List user groups
    # =====================
    if request.method == "GET":
        groups = Group.objects.filter(members=request.user)

        return Response({
            "groups": [
                {
                    "id": g.id,
                    "name": g.name,
                    "members": [
                        {"id": u.id, "username": u.username}
                        for u in g.members.all()
                    ]
                }
                for g in groups
            ]
        })

    # =====================
    # POST: Create group
    # =====================
    # if request.method == "POST":
    #     name = request.data.get("name")
    #     member_ids = request.data.get("members", [])

    #     if not name:
    #         return Response(
    #             {"error": "Group name is required"},
    #             status=400
    #         )

    #     if not isinstance(member_ids, list):
    #         return Response(
    #             {"error": "members must be a list of user IDs"},
    #             status=400
    #         )

    #     group = Group.objects.create(name=name)

    #     # creator always added
    #     group.members.add(request.user)

    #     # add other members
    #     users = User.objects.filter(id__in=member_ids)
    #     group.members.add(*users)

    #     return Response({
    #         "id": group.id,
    #         "name": group.name,
    #         "members": [
    #             {"id": u.id, "username": u.username}
    #             for u in group.members.all()
    #         ]
    #     }, status=201)

    if request.method == "POST":
        name = request.data.get("name")
        member_ids = request.data.get("members", []) 

        if not name:
            return Response(
                {"error": "Group name is required"},
                status=400
            )

        if not isinstance(member_ids, list):
            return Response(
                {"error": "members must be a list of user IDs"},
                status=400
            )
        with transaction.atomic():
            group = Group.objects.create(name=name)

            # creator always added
            group.members.add(request.user)

            # add other members
            users = User.objects.filter(id__in=member_ids).exclude(id=request.user.id)
            group.members.add(*users)

        # -------------------------------
        # 🔥 REAL-TIME EMIT (NEW)
        # -------------------------------
        channel_layer = get_channel_layer()

        group_payload = {
            "id": group.id,
            "name": group.name,
            "members": [
                {"id": u.id, "username": u.username}
                for u in group.members.all()
            ]
        }

        for member in group.members.all():
            async_to_sync(channel_layer.group_send)(
                f"user_{member.id}",
                {
                    "type": "group_created",
                    "group": group_payload
                }
            )

        return Response(group_payload, status=201)

@api_view(["GET", "PATCH", "DELETE"])
@permission_classes([IsAuthenticated])
def group_detail(request, group_id):

    try:
        group = (
            Group.objects
            .prefetch_related("members")   # 🔥 prevents N+1
            .get(id=group_id, members=request.user)
        )
    except Group.DoesNotExist:
        return Response({"error": "Group not found"}, status=404)

    # ====================================================
    # 🔹 GET
    # ====================================================
    if request.method == "GET":
        return Response(serialize_group(group), status=200)

    # ====================================================
    # 🔹 PATCH (Update Group)
    # ====================================================
    if request.method == "PATCH":

        name = request.data.get("name")
        add_members = request.data.get("add_members", [])
        remove_members = request.data.get("remove_members", [])

        with transaction.atomic():

            if name:
                group.name = name
                group.save(update_fields=["name"])  # 🔥 optimized update

            if isinstance(add_members, list) and add_members:
                users_to_add = User.objects.filter(id__in=add_members)
                group.members.add(*users_to_add)

            if isinstance(remove_members, list) and remove_members:
                users_to_remove = User.objects.filter(id__in=remove_members)
                group.members.remove(*users_to_remove)

        # Refresh members efficiently
        group.refresh_from_db()
        group = (
            Group.objects
            .prefetch_related("members")
            .get(id=group.id)
        )

        payload = serialize_group(group)
        members = list(group.members.all())

        emit_group_event(
            members=members,
            event_type="group_updated",
            payload={"group": payload}
        )

        return Response(payload, status=200)

    # ====================================================
    # 🔹 DELETE (Delete Group)
    # ====================================================
    if request.method == "DELETE":

        members = list(group.members.all())
        group_id = group.id

        group.delete()

        emit_group_event(
            members=members,
            event_type="group_deleted",
            payload={"group_id": group_id}
        )

        return Response(status=204)

    

@api_view(["GET"])
@permission_classes([IsAuthenticated])
def group_messages_api(request, group_id):
    group = get_object_or_404(Group, id=group_id)

    if not group.members.filter(id=request.user.id).exists():
        return Response({"error": "Forbidden"}, status=403)

    # ensure_group_read_state(group, request.user)

    # read_state = GroupReadState.objects.get(
    #     group=group,
    #     user=request.user
    # )
    read_state, created = GroupReadState.objects.get_or_create(
        group=group,
        user=request.user,
        defaults={"last_read_at": None}
    )
    # for member in group.members.all():
    #     GroupReadState.objects.get_or_create(
    #         group=group,
    #         user=member
    #     )



    before = request.GET.get("before")
    limit = int(request.GET.get("limit", 10))

    unread_count = 0
    if not before:
        if read_state.last_read_at is None:
            unread_count = GroupMessage.objects.filter(
                group=group
            ).exclude(sender=request.user).count()
        else:
            unread_count = GroupMessage.objects.filter(
                group=group,
                timestamp__gt=read_state.last_read_at
            ).exclude(sender=request.user).count()

    qs = GroupMessage.objects.filter(group=group)

    if before:
        qs = qs.filter(timestamp__lt=before)

    messages = (
        qs.select_related("sender")
          .order_by("-timestamp")[:limit]
    )

    messages_data = [
        {
            "id": m.id,
            "sender": m.sender.username,
            "text": m.text,
            "timestamp": m.timestamp.isoformat(),
        }
        for m in reversed(messages)
    ]

    return Response({
        "group": {
            "id": group.id,
            "name": group.name,
        },
        "messages": messages_data,
        "unread_count": unread_count,
        "has_more": len(messages) == limit,
    })



# @api_view(["GET"])
# @permission_classes([IsAuthenticated])
# def group_messages_api(request, group_id):
#     group = get_object_or_404(Group, id=group_id)
    
    
#     # 🔒 Membership check
#     if not group.members.filter(id=request.user.id).exists():
#         return Response({"error": "Forbidden"}, status=403)
#     ensure_group_read_state(group, request.user)
#     read_state = GroupReadState.objects.get(
#     group=group,
#     user=request.user
#     )

#     unread_count = GroupMessage.objects.filter(
#         group=group,
#         timestamp__gt=read_state.last_read_at
#     ).exclude(sender=request.user).count()
#     before = request.GET.get("before")
#     limit = int(request.GET.get("limit", 10))
#     # unread count ONLY on first page
#     unread_count = 0
#     if not before:
#         if read_state.last_read_at is None:
#             unread_count = GroupMessage.objects.filter(
#                 group=group
#             ).exclude(sender=request.user).count()
#         else:
#             unread_count = GroupMessage.objects.filter(
#                 group=group,
#                 timestamp__gt=read_state.last_read_at
#             ).exclude(sender=request.user).count()

#     qs = GroupMessage.objects.filter(group=group)

#     if before:
#         qs = qs.filter(timestamp__lt=before)

#     messages = (
#         qs.select_related("sender")
#         .order_by("-timestamp")[:limit]
#     )

#     messages_data = [
#         {
#             "id": m.id,
#             "sender": m.sender.username,
#             "text": m.text,
#             "timestamp": m.timestamp.isoformat(),
#         }
#         for m in reversed(messages)
#     ]

#     return Response({
#         "group": {
#             "id": group.id,
#             "name": group.name,
#         },
#         "messages": messages_data,
#         "unread_count": unread_count,
#         "has_more": len(messages) == limit,
#     })

@api_view(["POST"])
@permission_classes([IsAuthenticated])
def send_group_message_api(request, group_id):
    group = get_object_or_404(Group, id=group_id)

    # 🔒 Membership check
    if request.user not in group.members.all():
        return Response({"error": "Forbidden"}, status=403)

    text = request.data.get("message", "").strip()
    if not text:
        return Response({"error": "Message required"}, status=400)

    msg = GroupMessage.objects.create(
        group=group,
        sender=request.user,
        text=text
    )

    # 🔁 Create MessageStatus for all members except sender
    statuses = []
    for member in group.members.exclude(id=request.user.id):
        statuses.append(
            MessageStatus(
                message=msg,
                user=member
            )
        )
    MessageStatus.objects.bulk_create(statuses)

    return Response({
        "id": msg.id,
        "sender": request.user.username,
        "text": msg.text,
        "timestamp": msg.timestamp.isoformat()
    }, status=201)

@api_view(["GET"])
@permission_classes([IsAuthenticated])
def group_message_status_api(request, group_id, message_id):
    message = get_object_or_404(
        GroupMessage,
        id=message_id,
        group_id=group_id
    )

    if message.sender != request.user:
        return Response({"error": "Forbidden"}, status=403)

    statuses = MessageStatus.objects.filter(
        message=message
    ).select_related("user")

    return Response([
        {
            "user": s.user.username,
            "delivered_at": s.delivered_at,
            "seen_at": s.seen_at
        }
        for s in statuses
    ])

@api_view(["POST"])
@permission_classes([IsAuthenticated])
def mark_group_message_seen_api(request, group_id, message_id):
    status = get_object_or_404(
        MessageStatus,
        message_id=message_id,
        user=request.user
    )

    if status.seen_at is None:
        status.seen_at = timezone.now()
        status.save(update_fields=["seen_at"])

    return Response({"success": True})


@api_view(["GET"])
@permission_classes([IsAuthenticated])
def conversation_list_api(request):
    user = request.user
    conversations_data = []

    # =========================
    # DIRECT CONVERSATIONS
    # =========================
    conversations = Conversation.objects.filter(
        Q(user1=user) | Q(user2=user),
        message__isnull=False
    ).distinct()
    # conversations = Conversation.objects.filter(
    #     Q(user1=user) | Q(user2=user),
    #     user1__isnull=False,
    #     user2__isnull=False,
    #     user1__in=User.objects.all(),
    #     user2__in=User.objects.all(),
    # )



    for convo in conversations:
        other_user = convo.user2 if convo.user1 == user else convo.user1

        # last_message = (
        #     Message.objects
        #     .filter(conversation=convo)
        #     .order_by("-timestamp")
        #     .first()
        # )
        last_message = (
            convo.message
            .order_by("-timestamp")
            .only("text", "timestamp")
            .first()
        )


        read_state, _ = ConversationReadState.objects.get_or_create(
            conversation=convo,
            user=user
        )

        if read_state.last_read_at:
            unread_count = Message.objects.filter(
                conversation=convo,
                timestamp__gt=read_state.last_read_at
            ).exclude(sender=user).count()
        else:
            unread_count = Message.objects.filter(
                conversation=convo
            ).exclude(sender=user).count()

        conversations_data.append({
            "type": "direct",
            "conversation_id": convo.id,
            "chat_with": {
                "id": other_user.id,
                "username": other_user.username,
            },
            "last_message": {
                "text": last_message.text if last_message else "",
                "timestamp": last_message.timestamp.isoformat() if last_message else None,
            },
            "unread_count": unread_count,
        })

    # =========================
    # GROUP CONVERSATIONS
    # =========================
    groups = Group.objects.filter(
        members=user,
        groupmessage__isnull=False
    ).distinct()


    for group in groups:
        last_message = (
            GroupMessage.objects
            .filter(group=group)
            .order_by("-timestamp")
            .first()
        )

        read_state, _ = GroupReadState.objects.get_or_create(
            group=group,
            user=user
        )

        if read_state.last_read_at:
            unread_count = GroupMessage.objects.filter(
                group=group,
                timestamp__gt=read_state.last_read_at
            ).exclude(sender=user).count()
        else:
            unread_count = GroupMessage.objects.filter(
                group=group
            ).exclude(sender=user).count()

        conversations_data.append({
            "type": "group",
            "group_id": group.id,
            "name": group.name,
            "last_message": {
                "text": last_message.text if last_message else "",
                "timestamp": last_message.timestamp.isoformat() if last_message else None,
            },
            "unread_count": unread_count,
        })

    # =========================
    # SORT BY LAST MESSAGE TIME
    # =========================
    conversations_data.sort(
        key=lambda x: x["last_message"]["timestamp"] or "",
        reverse=True
    )

    return Response({
        "conversations": conversations_data
    })


def serialize_group(group):
    return {
        "id": group.id,
        "name": group.name,
        "members": [
            {"id": member.id, "username": member.username}
            for member in group.members.all()
        ]
    }


def emit_group_event(members, event_type, payload):
    """
    Optimized emitter:
    - No DB calls inside loop
    - Uses pre-fetched members
    """
    channel_layer = get_channel_layer()

    for member in members:
        async_to_sync(channel_layer.group_send)(
            f"user_{member.id}",
            {
                "type": event_type,
                **payload
            }
        )
