from django.shortcuts import render, get_object_or_404, redirect
from django.contrib.auth.decorators import login_required
from django.contrib.auth.models import User
from django.utils import timezone
from django.http import JsonResponse

from .models import Message, Group, GroupMessage, MessageStatus


@login_required
def user_list(request):
    users = User.objects.exclude(id=request.user.id)
    groups = Group.objects.filter(members=request.user)

    return render(request, "chat/user_list.html", {
        "users": users,
        "groups": groups
    })


@login_required
def chat_detail(request, user_id):
    other_user = get_object_or_404(User, id=user_id)

    messages = Message.objects.filter(
        sender__in=[request.user, other_user],
        receiver__in=[request.user, other_user]
    ).order_by("timestamp")

    return render(
        request,
        "chat/chat_detail.html",
        {
            "other_user": other_user,
            "messages": messages
        }
    )


@login_required
def create_group(request):
    users = User.objects.exclude(id=request.user.id)

    if request.method == "POST":
        group_name = request.POST.get("group_name")
        member_ids = request.POST.getlist("members")

        if group_name:
            group = Group.objects.create(name=group_name)
            group.members.add(request.user)
            group.members.add(*member_ids)

            return redirect("group_chat_detail", group_id=group.id)

    return render(request, "chat/create_group.html", {
        "users": users
    })


@login_required
def group_chat_detail(request, group_id):
    group = get_object_or_404(Group, id=group_id)

    # 🔒 Security check
    if request.user not in group.members.all():
        return render(request, "chat/forbidden.html")

    # ✅ DELIVERY MECHANISM (offline + rejoin safe)
    MessageStatus.objects.filter(
        message__group=group,
        user=request.user,
        delivered_at__isnull=True
    ).update(delivered_at=timezone.now())

    messages = GroupMessage.objects.filter(
        group=group
    ).order_by("timestamp")

    # ✅ PRE-COMPUTE STATUS ONLY FOR SENDER MESSAGES
    message_status = {}
    for msg in messages:
        if msg.sender == request.user:
            qs = MessageStatus.objects.filter(message=msg)
            total = qs.count()

            if total == 0:
                message_status[msg.id] = "sent"
            elif qs.filter(seen_at__isnull=False).count() == total:
                message_status[msg.id] = "seen"
            elif qs.filter(delivered_at__isnull=False).count() == total:
                message_status[msg.id] = "delivered"
            else:
                message_status[msg.id] = "sent"

    return render(
        request,
        "chat/group_chat_detail.html",
        {
            "group": group,
            "messages": messages,
            "message_status": message_status,
        }
    )


@login_required
def get_message_delivery_details(request, message_id):
    # Only the sender can see delivery details
    message = get_object_or_404(GroupMessage, id=message_id)

    if message.sender != request.user:
        return JsonResponse({"error": "Unauthorized"}, status=403)

    statuses = MessageStatus.objects.filter(message=message).select_related("user")

    data = []
    for s in statuses:
        data.append({
            "user": s.user.username,
            "delivered_at": s.delivered_at.strftime("%H:%M") if s.delivered_at else None
        })

    return JsonResponse(data, safe=False)
