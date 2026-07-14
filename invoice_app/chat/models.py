
from django.db import models
from django.contrib.auth.models import User


class Conversation (models.Model):
    user1=models.ForeignKey(User,on_delete=models.CASCADE,related_name="conversation_as_user_1")
    user2=models.ForeignKey(User,on_delete=models.CASCADE,related_name="conversation_as_user_2")
    cerated_at=models.DateTimeField(auto_now_add=True)

    class Meta:
        constraints=[
            models.UniqueConstraint(
                fields=["user1","user2"],
                name="unique_conversation_pair"
            ),
            models.CheckConstraint(
            condition=~models.Q(user1=models.F("user2")),
            name="prevent_self_conversation"
        ),
        models.CheckConstraint(
            condition=models.Q(user1__lt=models.F("user2")),
            name="enforce_user_order"
        ),


        ]

    def __str__(self):
        return f"Conversation {self.user1_id}&{self.user2_id}"

class Message(models.Model):
    conversation = models.ForeignKey(
        Conversation
        ,on_delete=models.CASCADE,
        related_name="message",
    )
    sender = models.ForeignKey(
        User,
        on_delete=models.CASCADE,
        related_name='sent_messages'
    )
    receiver = models.ForeignKey(
        User,
        on_delete=models.CASCADE,
        related_name='received_messages'
    )
    text = models.TextField()
    timestamp = models.DateTimeField(auto_now_add=True)
   
   
    class Meta:
        indexes = [
            models.Index(fields=["conversation", "timestamp"]),
            # for sender filtering
            models.Index(fields=["conversation", "sender"]),
            models.Index(fields=["timestamp"])

        ]
    def __str__(self):
        return f"{self.sender} → {self.receiver}"


class Group(models.Model):
    name = models.CharField(max_length=100)
    members = models.ManyToManyField(User, related_name="chat_groups")
    created_at = models.DateTimeField(auto_now_add=True)
    class Meta:
        indexes = [
            models.Index(fields=["name"]),
        ]

    def __str__(self):
        return self.name


class GroupMessage(models.Model):
    group = models.ForeignKey(Group, on_delete=models.CASCADE)
    sender = models.ForeignKey(User, on_delete=models.CASCADE)
    text = models.TextField()
    timestamp = models.DateTimeField(auto_now_add=True)

    class Meta:
        indexes = [
            models.Index(fields=["group", "timestamp"]),
        ]

    def __str__(self):
        return f"{self.sender} -> {self.group}"


class MessageStatus(models.Model):
    message = models.ForeignKey(
        GroupMessage,
        on_delete=models.CASCADE,
        related_name="statuses"
    )
    user = models.ForeignKey(User, on_delete=models.CASCADE)

    delivered_at = models.DateTimeField(null=True, blank=True)
    seen_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        unique_together = ("message", "user")


class Notification(models.Model):
    NOTIFICATION_TYPES = (
        ("direct", "Direct Message"),
        ("group", "Group Message"),
        ("system", "System"),
    )

    STATUS_CHOICES = (
        ("pending", "Pending"),
        ("sent", "Sent"),
        ("failed", "Failed"),
    )

    user = models.ForeignKey(
        User,
        on_delete=models.CASCADE,
        related_name="notifications"
    )

    notif_type = models.CharField(
        max_length=20,
        choices=NOTIFICATION_TYPES
    )

    ref_id = models.IntegerField(
        help_text="conversation_id or group_id"
    )

    payload = models.JSONField()

    status = models.CharField(
        max_length=10,
        choices=STATUS_CHOICES,
        default="pending"
    )

    created_at = models.DateTimeField(auto_now_add=True)
    sent_at = models.DateTimeField(null=True, blank=True)
    error = models.TextField(null=True, blank=True)

    def __str__(self):
        return f"Notification(user={self.user_id}, type={self.notif_type}, status={self.status})"

class DeviceToken(models.Model):
    user = models.ForeignKey(
        User,
        on_delete=models.CASCADE,
        related_name="device_tokens"
    )
    token = models.CharField(max_length=255, unique=True)
    created_at = models.DateTimeField(auto_now_add=True)


# for unread count
class ConversationReadState(models.Model):
    conversation = models.ForeignKey(
        Conversation,
        on_delete=models.CASCADE,
        related_name="read_states"
    )
    user = models.ForeignKey(User, on_delete=models.CASCADE)
    last_read_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        unique_together = ("conversation", "user")
        indexes = [
            models.Index(fields=["conversation", "user"]),
        ]


class GroupReadState(models.Model):
    group = models.ForeignKey(
        Group,
        on_delete=models.CASCADE,
        related_name="read_states"
    )
    user = models.ForeignKey(User, on_delete=models.CASCADE)
    last_read_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        unique_together = ("group", "user")
        indexes = [
            models.Index(fields=["group", "user"]),
        ]
