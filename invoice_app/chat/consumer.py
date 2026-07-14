import json
from channels.generic.websocket import AsyncWebsocketConsumer
from django.contrib.auth.models import User
from channels.db import database_sync_to_async
from django.utils import timezone
import asyncio
import time
from chat.utils import get_or_create_conversation
from .models import Message, Group, GroupMessage, MessageStatus ,ConversationReadState ,Conversation
from chat.core.presence.services import (
    mark_user_connected,
    mark_user_disconnected,
    mark_chat_active,
    mark_chat_inactive,
)

from chat.tasks import notify_group_message
from chat.tasks import notify_direct_message
from chat.last_read import ensure_direct_read_state , ensure_group_read_state
from django.db import transaction

class UnifiedConsumer(AsyncWebsocketConsumer):

    async def connect(self):
        self.user = self.scope["user"]

        if self.user.is_anonymous:
            await self.close()
            return

        # Personal group (direct + inbox)
        self.user_group = f"user_{self.user.id}"
        await self.channel_layer.group_add(
            self.user_group,
            self.channel_name
        )

        # Join all groups user belongs to
        
        group_ids = await self.get_user_group_ids()
        for gid in group_ids:
            await self.channel_layer.group_add(
                f"group_{gid}",
                self.channel_name
            )
            await self.channel_layer.group_add(
                f"group_inbox_{gid}",
                self.channel_name
            )
            

        self.active_chat = None

        await self.accept()
        print("USER CONNECTED:", self.user.id)
        print("GROUP IDS ON CONNECT:", group_ids)

        print("JOINED GROUP:", self.user_group)
        print("CHANNEL NAME:", self.channel_name)

        mark_user_connected(self.user.id)

    async def disconnect(self, close_code):
        if hasattr(self, "user") and self.user.is_authenticated:
            mark_user_disconnected(self.user.id)

        await self.channel_layer.group_discard(
            self.user_group,
            self.channel_name
        )

    # =====================================================
    # CENTRAL RECEIVE ROUTER
    # =====================================================
    async def receive(self, text_data):
        try:
            print("RECEIVED FROM FRONT END:", text_data)

            data = json.loads(text_data)
        except Exception:
            return

        event_type = data.get("type")

        if event_type == "direct_message":
            await self.handle_direct_message(data)

        elif event_type == "group_message":
            await self.handle_group_message(data)

        elif event_type == "read_ack":
            await self.handle_read_ack(data)

        elif event_type == "chat_open":
            print("✅ CHAT OPEN RECEIVED")
            self.active_chat = data

            chat_type = data.get("chat_type")

            if chat_type == "direct":
                conversation_id = data.get("conversation_id")
                await self.init_direct_state_by_id(conversation_id)

            elif chat_type == "group":
                group_id = data.get("group_id")
                await self.init_group_state(group_id, self.user.id)

        elif event_type == "ping":
            await self.send(json.dumps({"type": "pong"}))
        elif event_type == "delivery_ack":
            await self.handle_delivery_ack(data)

        elif event_type == "seen_ack":
            await self.handle_seen_ack(data)


    # =====================================================
    # DIRECT MESSAGE HANDLER
    # =====================================================
    async def handle_direct_message(self, data):
        print("DIRECT MESSAGE HANDLER CALLED")
        


        receiver_id = data.get("receiver_id")
        print("SENDING TO:", f"user_{receiver_id}")
        message = data.get("message", "").strip()
        temp_id = data.get("temp_id")

        if not message:
            return

        receiver = await self.get_user_safe(receiver_id)
        print(receiver)
        if not receiver:
            return

        conversation = await database_sync_to_async(
            get_or_create_conversation
        )(self.user, receiver)

        saved_message = await self.save_message(
            conversation_id=conversation.id,
            sender_id=self.user.id,
            receiver_id=receiver.id,
            message=message
        )
        from channels.layers import get_channel_layer
        layer = get_channel_layer()

        print("GROUPS IN MEMORY:", layer.groups)


        # Send to both users
        await self.channel_layer.group_send(
            f"user_{receiver.id}",
            {
                "type": "chat_message",
                "chat_type": "direct",
                "conversation_id": conversation.id,
                "sender_id": self.user.id,
                "message": saved_message.text,
                "timestamp": saved_message.timestamp.isoformat(),
                "temp_id": temp_id
            }
        )

        await self.channel_layer.group_send(
            f"user_{self.user.id}",
            {
                "type": "chat_message",
                "chat_type": "direct",
                "conversation_id": conversation.id,
                "sender_id": self.user.id,
                "message": saved_message.text,
                "timestamp": saved_message.timestamp.isoformat(),
                "temp_id": temp_id
            }
        )
        print("SENDING TO GROUP:", f"user_{receiver.id}")


        notify_direct_message.delay(
            sender_id=self.user.id,
            receiver_id=receiver.id,
            conversation_id=conversation.id,
            message=message,
        )

        # Inbox preview update
        await self.channel_layer.group_send(
            f"user_{receiver.id}",
            {
                "type": "inbox_update",
                "chat_type": "direct",
                "conversation_id": conversation.id,
                "last_message": {
                    "text": saved_message.text,
                    "timestamp": saved_message.timestamp.isoformat(),
                    "sender_id": self.user.id,
                }
            }
        )

    # =====================================================
    # GROUP MESSAGE HANDLER
    # =====================================================
    async def handle_group_message(self, data):

        group_id = data.get("group_id")
        message_text = data.get("message", "").strip()
        temp_id = data.get("temp_id")

        if not message_text:
            return

        message_id = await self.create_group_message(
            self.user.id,
            group_id,
            message_text
        )
        print("SENDING TO GROUP:", f"group_{group_id}")


        await self.channel_layer.group_send(
            f"group_{group_id}",
            {
                "type": "group_message",
                "group_id": group_id,
                "message_id": message_id,
                "sender_id": self.user.id,
                "message": message_text,
                "sender": self.user.username,
                "timestamp": timezone.now().isoformat(),
                "temp_id": temp_id
            }
        )

        notify_group_message.delay(
            sender_id=self.user.id,
            group_id=group_id,
            message=message_text,
        )

        await self.channel_layer.group_send(
            f"group_inbox_{group_id}",
            {
                "type": "group_inbox_update",
                "group_id": group_id,
                "sender_id": self.user.id,
                "message": message_text,
                "sender": self.user.username,
                "timestamp": timezone.now().isoformat(),
            }
        )
    # =====================================================
    # GROUP CREATE
    # =====================================================
    # async def group_created(self, event):
    #     """
    #     This will be triggered later from HTTP API
    #     """
    #     await self.send(text_data=json.dumps({
    #         "type": "group_created",
    #         "group": event["group"]
    #     }))
    async def group_created(self, event):
        print("NEW GROUP EVENT FOR USER:", self.user.id)

        group_id = event["group"]["id"]

        # Join the new group dynamically
        await self.channel_layer.group_add(
            f"group_{group_id}",
            self.channel_name
        )

        await self.channel_layer.group_add(
            f"group_inbox_{group_id}",
            self.channel_name
        )

        print("DYNAMIC JOIN:", f"group_{group_id}")

        await self.send(text_data=json.dumps({
            "type": "group_created",
            "group": event["group"]
        }))


    # =====================================================
    # READ ACK HANDLER
    # =====================================================
    async def handle_read_ack(self, data):

        chat_type = data.get("chat_type")

        if chat_type == "direct":
            conversation_id = data.get("conversation_id")
            await self.mark_direct_read(conversation_id)

        elif chat_type == "group":
            group_id = data.get("group_id")
            await self.mark_group_read(group_id, self.user.id)

    # =====================================================
    # EVENT RECEIVERS
    # =====================================================
    async def chat_message(self, event):
        print("DELIVERING TO USER:", self.user.id)
        print("EVENT DATA:", event)
        await self.send(text_data=json.dumps(event))

    async def group_message(self, event):
        print("GROUP MESSAGE DELIVERED TO:", self.user.id)
        await self.send(text_data=json.dumps(event))

    async def inbox_update(self, event):
        await self.send(text_data=json.dumps(event))

    async def group_inbox_update(self, event):
        await self.send(text_data=json.dumps(event))

    # =====================================================
    # DATABASE HELPERS (KEEP YOUR ORIGINAL ONES)
    # =====================================================

    @database_sync_to_async
    def get_user_safe(self, user_id):
        return User.objects.filter(id=user_id).first()

    @database_sync_to_async
    def get_user_group_ids(self):
        return list(
            Group.objects
            .filter(members=self.user)
            .values_list("id", flat=True)
        )

    @database_sync_to_async
    def save_message(self, conversation_id, sender_id, receiver_id, message):
        return Message.objects.create(
            conversation_id=conversation_id,
            sender_id=sender_id,
            receiver_id=receiver_id,
            text=message
        )

    @database_sync_to_async
    def create_group_message(self, user_id, group_id, text):
        with transaction.atomic():
            user = User.objects.get(id=user_id)
            group = Group.objects.get(id=group_id)

            msg = GroupMessage.objects.create(
                sender=user,
                group=group,
                text=text
            )

            members = group.members.exclude(id=user_id)

            MessageStatus.objects.bulk_create([
                MessageStatus(message=msg, user=member)
                for member in members
            ])

            return msg.id

    @database_sync_to_async
    def mark_direct_read(self, conversation_id):
        ConversationReadState.objects.update_or_create(
            conversation_id=conversation_id,
            user=self.user,
            defaults={"last_read_at": timezone.now()}
        )

    @database_sync_to_async
    def mark_group_read(self, group_id, user_id):
        from .models import GroupReadState
        read_state, _ = GroupReadState.objects.get_or_create(
            group_id=group_id,
            user_id=user_id
        )
        read_state.last_read_at = timezone.now()
        read_state.save(update_fields=["last_read_at"])
    
    @database_sync_to_async
    def init_direct_state_by_id(self, conversation_id):
       

        conversation = Conversation.objects.get(id=conversation_id)
        ensure_direct_read_state(conversation, self.user)

    @database_sync_to_async
    def init_group_state(self, group_id, user_id):
        

        group = Group.objects.get(id=group_id)
        user = User.objects.get(id=user_id)

        ensure_group_read_state(group, user)
    
    @database_sync_to_async
    def get_group_id_from_message(self, message_id):
        return GroupMessage.objects.get(id=message_id).group_id

    @database_sync_to_async
    def mark_delivered(self, user_id, message_id):
        MessageStatus.objects.filter(
            message_id=message_id,
            user_id=user_id,
            delivered_at__isnull=True
        ).update(delivered_at=timezone.now())

    @database_sync_to_async
    def is_delivered_to_all(self, message_id):
        return not MessageStatus.objects.filter(
            message_id=message_id,
            delivered_at__isnull=True
        ).exists()
    
    @database_sync_to_async
    def mark_seen(self, user_id, message_id):
        MessageStatus.objects.filter(
            message_id=message_id,
            user_id=user_id,
            seen_at__isnull=True
        ).update(seen_at=timezone.now())

    @database_sync_to_async
    def is_seen_by_all(self, message_id):
        return not MessageStatus.objects.filter(
            message_id=message_id,
            seen_at__isnull=True
        ).exists()
    
    async def handle_delivery_ack(self, data):
        message_id = data.get("message_id")

        await self.mark_delivered(self.user.id, message_id)
        await self.broadcast_delivery_status(message_id)

    async def handle_seen_ack(self, data):
        message_id = data.get("message_id")

        await self.mark_seen(self.user.id, message_id)
        await self.broadcast_seen_status(message_id)

    # async def broadcast_delivery_status(self, message_id):
    #     delivered = await self.is_delivered_to_all(message_id)
    #     if delivered:
    #         await self.channel_layer.group_send(
    #             f"group_{self.get_group_id_from_message(message_id)}",
    #             {
    #                 "type": "status_update",
    #                 "message_id": message_id,
    #                 "status": "delivered",
    #             }
    #         )
    async def broadcast_delivery_status(self, message_id):
        delivered = await self.is_delivered_to_all(message_id)
        if delivered:
            group_id = await self.get_group_id_from_message(message_id)

            await self.channel_layer.group_send(
                f"group_{group_id}",
                {
                    "type": "status_update",
                    "message_id": message_id,
                    "status": "delivered",
                }
            )

    
    async def broadcast_seen_status(self, message_id):
        seen = await self.is_seen_by_all(message_id)
        if seen:
            await self.channel_layer.group_send(
                f"group_{self.get_group_id_from_message(message_id)}",
                {
                    "type": "status_update",
                    "message_id": message_id,
                    "status": "seen",
                }
            )

    async def status_update(self, event):
        await self.send(json.dumps(event))
