import json
from channels.generic.websocket import AsyncWebsocketConsumer
from django.contrib.auth.models import User
from channels.db import database_sync_to_async
from django.utils import timezone
import asyncio
import time
from chat.utils import get_or_create_conversation
from .models import Message, Group, GroupMessage, MessageStatus ,ConversationReadState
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

IDLE_TIMEOUT=60
HEARTBEAT_INTERVAL=30
HEARTBEAT_TIMEOUT=10

# =========================
# ONE-TO-ONE CHAT (UNCHANGED)
# =========================
class ChatConsumer(AsyncWebsocketConsumer):
    async def connect(self):
        self.other_user_id = self.scope['url_route']['kwargs']['user_id']
        # print(self.other_user_id)
        self.user = self.scope['user']
        # print("WS USER:", self.scope["user"])

        if self.user.is_anonymous:
            await self.close()
            return
        self.receiver = await self.get_user_safe(self.other_user_id) # self.receiver = await self.get_user(self.other_user_id)
        # print(self.other_user_id, self.receiver, "for find bug")
        # print("self.user:", self.user.id)
        # print("other_user_id:", self.other_user_id)
        # print("receiver:", self.receiver)

        if not self.receiver:
            await self.close(code=4004)
            return

        # ✅ create / fetch conversation once
        self.conversation = await database_sync_to_async(
            get_or_create_conversation
        )(self.user, self.receiver)

        
        await self.init_read_state()
        users = sorted([self.user.id, self.other_user_id])
        self.room_name = f"chat_{users[0]}_{users[1]}"

        await self.channel_layer.group_add(
            self.room_name,
            self.channel_name
        )
        # mark_user_connected(self.user.id)
        await self.accept()
        mark_chat_active(
            self.user.id,
            "direct",
            int(self.scope["url_route"]["kwargs"]["user_id"])
        )
        # self.last_activity=time.time()
        # self.idle_task=asyncio.create_task(self.check_idle())
        # self.last_pong=time.time()
        # self.heartbeat_task=asyncio.create_task(self.send_heartbeat())
        # print("heartbeat disabled")
    
    async def send_heartbeat(self):
        try:
            while True:
                await asyncio.sleep(HEARTBEAT_INTERVAL)
                if time.time() - self.last_pong > HEARTBEAT_TIMEOUT:
                    print("[DEBUG] Heartbeat timeout detected — close skipped")
                    # await self.close(code=4001) 
                    # break
                await self.send(text_data=json.dumps({"type": "ping"}))
        except asyncio.CancelledError:
            pass
    
    async def check_idle(self):
        try:
            while True:
                await asyncio.sleep(10)
                idle_for=time.time()-self.last_activity
                if idle_for>IDLE_TIMEOUT:
                    await self.close(code=4000)
                    break
        except asyncio.CancelledError:
            pass

    # async def disconnect(self, close_code):
    #     mark_user_disconnected(self.user.id)
    #     if hasattr(self, "heartbeat_task"):
    #         self.heartbeat_task.cancel()
    # async def disconnect(self, close_code):
    #     if hasattr(self, "user") and self.user.is_authenticated:
    #         mark_user_disconnected(self.user.id)

    #     if hasattr(self,"idle_task"):
    #         self.idle_task.cancel()
        
    #     await self.channel_layer.group_discard(
    #         self.room_name,
    #         self.channel_name
    #     )
    async def disconnect(self, close_code):
        if hasattr(self, "user") and self.user.is_authenticated:
            mark_chat_inactive(self.user.id)
            # mark_user_disconnected(self.user.id)

         # ✅ SAFETY CHECK
        if hasattr(self, "room_name"):
            await self.channel_layer.group_discard(
                self.room_name,
                self.channel_name
            )

    # async def receive(self, text_data):
    #     # self.last_activity=time.time()
    #     data = json.loads(text_data)
    #     if data.get("type")=="ping":
    #         await self.send(text_data=json.dumps({"type":"pong"}))
    #         return
    #     message = data.get('message', '').strip()
    #     if not message:
    #         return

    #     receiver = await self.get_user(self.other_user_id)
    #     self.conversation = await database_sync_to_async(
    #             get_or_create_conversation
    #         )(self.user, receiver)
        
    #     await self.save_message(self.conversation,self.user, receiver, message)
    #     # 🔔 STEP-4: notification decision (1-1)
    #     notify = should_send_notification(
    #         receiver.id,
    #         "direct",
    #         self.conversation.id
    #     )

        

    #     if notify:
    #         notif = create_notification(
    #             user_id=receiver.id,
    #             notif_type="direct",
    #             ref_id=self.conversation.id,
    #             payload={
    #                 "sender": self.user.username,
    #                 "message": message,
    #             }
    #         )

    #         process_notification.delay(notif.id)


    #     await self.channel_layer.group_send(
    #         self.room_name,
    #         {   'conversation_id': self.conversation.id,
    #             'type': 'chat_message',
    #             'sender': self.user.username,
    #             'message': message
    #         }
    #     )
    

    async def receive(self, text_data):
        try:
            print("SEND TIME:", timezone.now())
            # print("RAW PAYLOAD:", text_data)
            # print("CHANNEL:", self.channel_name)
            # print("USER:", self.user.id)

            

            data = json.loads(text_data)
            temp_id=data.get("temp_id")
            # print("DATA:", data)
        except (TypeError , ValueError):
            return
        except Exception as e:
            print("RECEIVE ERROR:", e)
            return
        if data.get("type") =="read_ack":
            await self.mark_direct_read()
            return

        if data.get("type") == "ping":
            await self.send(text_data=json.dumps({"type": "pong"}))
            return

        message = data.get("message", "").strip()
        if not message:
            return

        # receiver = await self.get_user(self.other_user_id)

        # self.conversation = await database_sync_to_async(
        #     get_or_create_conversation
        # )(self.user, receiver)

        # await self.save_message(self.conversation, self.user, self.receiver, message) #saved_message=
        # message_id=saved_message.id
        # # 🔔 Step-4/5: decision gate
        # notify = should_send_notification(
        #     self.receiver.id,
        #     "direct",
        #     self.conversation.id
        # )

        # if notify:
        #     notif = await self.create_notification_db(
        #         user_id=self.receiver.id,
        #         notif_type="direct",
        #         ref_id=self.conversation.id,
        #         payload={
        #             "sender": self.user.username,
        #             "message": message,
        #         }
        #     )

        #     await self.handle_notification_db(notif.id)
        
        await self.save_message(
            conversation_id=self.conversation.id,
            sender_id=self.user.id,
            receiver_id=self.receiver.id,
            message=message
        )
        await self.channel_layer.group_send(
            self.room_name,
            {
                "type": "chat_message",
                # "message_id": message_id,
                "conversation_id": self.conversation.id,
                "sender": self.user.username,
                # "unread_count": unread_count,
                "sender_id":self.user.id,
                "message": message,
                "temp_id":temp_id
            }
        )

        
        notify_direct_message.delay(
            sender_id=self.user.id,
            receiver_id=self.receiver.id,
            conversation_id=self.conversation.id,
            message=message,
        )
        
        # unread_count = await self.get_unread_count()
#         saved_message = await self.save_message(
#             conversation_id=self.conversation.id,
#             sender_id=self.user.id,
#             receiver_id=self.receiver.id,
#             message=message
#           )
        # await self.channel_layer.group_send(
        #     f"user_{self.receiver.id}",
        #     {
        #         "type": "inbox_update",
        #         "chat_type": "direct",
        #         "conversation_id": self.conversation.id,
        #         "last_message": {
        #             "text": saved_message.text,
        #             "timestamp": saved_message.timestamp.isoformat(),
        #             "sender_id": saved_message.sender_id,
        #         },
        #         "unread_count": unread_count,
        #     }
        # )



       
        # print(" BROADCAST SENT:", message)# for test the bug

        await self.channel_layer.group_send(
            f"user_{self.receiver.id}",
            {
                "type": "inbox_update",
                "chat_type": "direct",
                "conversation_id": self.conversation.id,
                "sender": self.user.username,
                # "unread_count": unread_count,
                "sender_id":self.user.id,
                "message": message,
                "timestamp": timezone.now().isoformat(),
            }
        )   


    async def chat_message(self, event):
        print("DELIVER TIME:", timezone.now())

        await self.send(text_data=json.dumps(event))

    @database_sync_to_async
    def get_user_safe(self, user_id):
        return User.objects.filter(id=user_id).first()
    @database_sync_to_async
    def save_message(self, conversation_id, sender_id, receiver_id, message):
        from django.contrib.auth.models import User
        from .models import Conversation

        
        conversation = Conversation.objects.get(id=conversation_id)
        sender = User.objects.get(id=sender_id)
        receiver = User.objects.get(id=receiver_id)            # for test the message bug
        msg = Message.objects.create(
                conversation_id=conversation_id,
                sender_id=sender_id,
                receiver_id=receiver_id,
                text=message
            )
            # for test the message bug

            # return Message.objects.create(
            #     conversation=conversation,
            #     sender=sender,
            #     receiver=receiver,
            #     text=message
            # )
            # print("✅ DB SAVED DIRECT:", msg.id)
        return msg


    # @database_sync_to_async
    # def save_message(self,conversation, sender, receiver, message):
    #     Message.objects.create(
    #         conversation=conversation,
    #         sender=sender,
    #         receiver=receiver,
    #         text=message
    #     )
    @database_sync_to_async
    def init_read_state(self):
            ensure_direct_read_state(self.conversation,self.user)
    @database_sync_to_async
    def mark_direct_read(self):
        ConversationReadState.objects.update_or_create(conversation=self.conversation,
                                                       user=self.user,
                                                       defaults={"last_read_at":timezone.now()})
    # @database_sync_to_async
    # def get_unread_count(self):
    #     read_state = ConversationReadState.objects.get_or_create(
    #         conversation=self.conversation,
    #         user=self.receiver
    #     )

    #     if read_state.last_read_at:
    #         return Message.objects.filter(
    #             conversation=self.conversation,
    #             timestamp__gt=read_state.last_read_at
    #         ).exclude(sender=self.receiver).count()
    #     else:
    #         return Message.objects.filter(
    #             conversation=self.conversation
    #         ).exclude(sender=self.receiver).count()
    # @database_sync_to_async
    # def get_unread_count(self):
    #     read_state, _ = ConversationReadState.objects.get_or_create(
    #         conversation=self.conversation,
    #         user=self.receiver
    #     )

    #     if read_state.last_read_at:
    #         return Message.objects.filter(
    #             conversation=self.conversation,
    #             timestamp__gt=read_state.last_read_at
    #         ).exclude(sender=self.receiver).count()
    #     else:
    #         return Message.objects.filter(
    #             conversation=self.conversation
    #         ).exclude(sender=self.receiver).count()
    @database_sync_to_async
    def get_unread_count(self):
        read_state = ConversationReadState.objects.get(
            conversation=self.conversation,
            user=self.receiver
        )

        if read_state.last_read_at:
            return Message.objects.filter(
                conversation=self.conversation,
                timestamp__gt=read_state.last_read_at
            ).exclude(sender=self.receiver).count()
        else:
            return Message.objects.filter(
                conversation=self.conversation
            ).exclude(sender=self.receiver).count()




# =========================
# GROUP CHAT (DELIVERED-TO-ALL)
# =========================
class GroupChatConsumer(AsyncWebsocketConsumer):

    async def connect(self):

        self.group_id = self.scope["url_route"]["kwargs"]["group_id"]
        self.user = self.scope["user"]

        if self.user.is_anonymous:
            await self.close()
            return
        self.group = await self.get_group(self.group_id)
        
        
        if not await self.is_group_member(self.user.id, self.group_id):
            await self.close()
            return
        await self.init_group_state(self.group_id, self.user.id)

        # await self.init_group_state()

        self.room_group_name = f"group_{self.group_id}"

        await self.channel_layer.group_add(
            self.room_group_name,
            self.channel_name
        )
        # mark_user_connected(self.user.id)
        # print("CONNECTED:", self.channel_name)

        await self.accept()
        mark_chat_active(
            self.user.id,
            "group",
            self.group_id
        )

        # self.last_activity=time.time()
        # self.idle_task=asyncio.create_task(self.check_idle())
        # self.last_pong = time.time()
        # self.heartbeat_task = asyncio.create_task(self.send_heartbeat())
        # print("heartbeat disabled")
    async def send_heartbeat(self):
        try:
            while True:
                await asyncio.sleep(HEARTBEAT_INTERVAL)
                if time.time() - self.last_pong > HEARTBEAT_TIMEOUT:
                    print("[DEBUG] Heartbeat timeout detected — close skipped")
                    # await self.close(code=4001) 
                    # break
                await self.send(text_data=json.dumps({"type": "ping"}))
        except asyncio.CancelledError:
            pass


    async def check_idle(self):
        try:
            while True:
                await asyncio.sleep(10)
                idle_for=time.time()-self.last_activity
                if idle_for>IDLE_TIMEOUT:
                    await self.close(code=4000)
                    break
        except asyncio.CancelledError:
            pass

    # async def disconnect(self, close_code):
    #     mark_user_disconnected(self.user.id)
    #     if hasattr(self, "heartbeat_task"):
    #         self.heartbeat_task.cancel()
    # async def disconnect(self, close_code):
    #     if hasattr(self, "user") and self.user.is_authenticated:
    #         mark_user_disconnected(self.user.id)

    #     if hasattr(self,"idle_task"):
    #         self.idle_task.cancel()
    #     await self.channel_layer.group_discard(
    #         self.room_group_name,
    #         self.channel_name
    #     )
    async def disconnect(self, close_code):
        if hasattr(self, "user") and self.user.is_authenticated:
            mark_chat_inactive(self.user.id)
            # mark_user_disconnected(self.user.id)

        await self.channel_layer.group_discard(
            self.room_group_name,
            self.channel_name
        )

    # async def receive(self, text_data):
    #     self.last_activity=time.time()
    #     data = json.loads(text_data)
    #     if data.get("type")=="ping":
    #         await self.send(text_data=json.dumps({"type":"pong"}))
    #         return

    #     # DELIVERY ACK ONLY
    #     if data.get("type") == "delivery_ack":
    #         await self.mark_delivered(self.user.id, data["message_id"])
    #         await self.broadcast_delivery_status(data["message_id"])
    #         return
    #     # SEEN ACK
    #     if data.get("type") == "seen_ack":
    #         await self.mark_seen(self.user.id, data["message_id"])
    #         await self.broadcast_seen_status(data["message_id"])
    #         return

    #     # NORMAL MESSAGE
    #     message_text = data.get("message", "").strip()
    #     if not message_text:
    #         return

    #     message_id = await self.create_message(
    #         self.user.id,
    #         self.group_id,
    #         message_text
    #     )
    #     # 🔔 STEP-4: notification decision (GROUP)
    #     members = await self.get_group_members(self.group_id)

    #     for member_id in members:
    #         if member_id == self.user.id:
    #             continue  # sender never notifies himself

    #         notify = should_send_notification(
    #             member_id,
    #             "group",
    #             self.group_id
    #         )

    #         if notify:
    #             notif = create_notification(
    #                 user_id=member_id,
    #                 notif_type="group",
    #                 ref_id=self.group_id,
    #                 payload={
    #                     "sender": self.user.username,
    #                     "message": message_text,
    #                     "group_id": self.group_id,
    #                 }
    #             )

    #             process_notification.delay(notif.id)


    #     await self.channel_layer.group_send(
    #         self.room_group_name,
    #         {
    #             "type": "group_message",
    #             "group_id": self.group_id,
    #             "message_id": message_id,
    #             "sender": self.user.username,
    #             "message": message_text,
    #         }
    #     )
    async def receive(self, text_data):
        try:
            print("SEND TIME:", timezone.now())
            # print("RAW PAYLOAD:", text_data)
            # print("CHANNEL:", self.channel_name)
            # print("USER:", self.user.id)
            data = json.loads(text_data)
            # print("DATA:", data)
        except (TypeError , ValueError):

            return
        except Exception as e:
            print("RECEIVE ERROR:", e)
            return
        if data.get("type")=="read_ack":
            await self.mark_group_read(self.group_id, self.user.id)
            return
        if data.get("type") == "ping":
            await self.send(text_data=json.dumps({"type": "pong"}))
            return

        message_text = data.get("message", "").strip()
        if not message_text:
            return

        message_id = await self.create_message(
            self.user.id,
            self.group_id,
            message_text
        )

        # members = await self.get_group_members(self.group_id)

        # for member_id in members:
        #     if member_id == self.user.id:
        #         continue

            # notify = should_send_notification(
            #     member_id,
            #     "group",
            #     self.group_id
            # )

            # if notify:
            #     notif = await self.create_notification_db(
            #         user_id=member_id,
            #         notif_type="group",
            #         ref_id=self.group_id,
            #         payload={
            #             "sender": self.user.username,
            #             "message": message_text,
            #             "group_id": self.group_id,
            #         }
            #     )

            # await self.handle_notification_db(notif.id)
        notify_group_message.delay(
            sender_id=self.user.id,
            group_id=self.group_id,
            message=message_text,
        )

        await self.channel_layer.group_send(
            self.room_group_name,
            {
                "type": "group_message",
                "group_id": self.group_id,
                "message_id": message_id,
                "sender": self.user.username,
                "message": message_text,
            }
        )
        # print("BROADCAST SENT:", message_id) # for test the message bug
        
        # members = self.group.members.exclude(id=self.user.id)

        await self.channel_layer.group_send(
            f"group_inbox_{self.group.id}",
            {
                "type": "group_inbox_update",
                "group_id": self.group.id,
                "group_name": self.group.name,
                "sender": self.user.username,
                "message": message_text,
                "timestamp": timezone.now().isoformat(),
            }
        )




    async def group_message(self, event):
        print("DELIVER TIME:", timezone.now())

        # print("DELIVERED TO SOCKET:", event["message_id"])# for test the message bug
        await self.send(text_data=json.dumps(event))

    async def status_update(self, event):
        await self.send(text_data=json.dumps(event))

    async def broadcast_delivery_status(self, message_id):
        delivered = await self.is_delivered_to_all(message_id)
        if delivered:
            await self.channel_layer.group_send(
                self.room_group_name,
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
                self.room_group_name,
                {
                    "type": "status_update",
                    "message_id": message_id,
                    "status": "seen",
                }
            )


            
    # =========================
    # DATABASE HELPERS
    # =========================
    @database_sync_to_async
    def get_group(self,group_id):
            return Group.objects.get(id=group_id)
    @database_sync_to_async
    def is_group_member(self, user_id, group_id):
        return Group.objects.filter(
            id=group_id,
            members__id=user_id
        ).exists()
    # @database_sync_to_async
    # def create_message(self, user_id, group_id, text):
    #     user = User.objects.get(id=user_id)

    #     msg = GroupMessage.objects.create(
    #         sender=user,
    #         group=self.group,
    #         text=text
    #     )

    #     members = self.group.members.exclude(id=user_id)

    #     statuses = [
    #         MessageStatus(message=msg, user=member)
    #         for member in members
    #     ]

    #     MessageStatus.objects.bulk_create(statuses)

    #     return msg.id

    @database_sync_to_async
    def create_message(self, user_id, group_id, text):
        from django.contrib.auth.models import User
        from .models import Group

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
            # print("DB SAVED GROUP:", msg.id)


            return msg.id



    # @database_sync_to_async
    # def create_message(self, user_id, group_id, text):
    #     user = User.objects.get(id=user_id)
    #     # group = Group.objects.get(id=group_id)

    #     msg = GroupMessage.objects.create(
    #         sender=user,
    #         group=self.group ,#gropu_id ,
    #         text=text
    #     )

    #     for member in self.group.members.exclude(id=user_id):
    #         MessageStatus.objects.create(
    #             message=msg,
    #             user=member
    #         )

    #     return msg.id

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
    
    @database_sync_to_async
    def get_group_members(self, group_id):
        return list(
            Group.objects
            .filter(id=group_id)
            .values_list("members__id", flat=True)
        )
    @database_sync_to_async
    def init_group_state(self, group_id, user_id):
        from django.contrib.auth.models import User
        from .models import Group
        from chat.last_read import ensure_group_read_state

        group = Group.objects.get(id=group_id)
        user = User.objects.get(id=user_id)

        ensure_group_read_state(group, user)
    @database_sync_to_async # changes happen
    def mark_group_read(self, group_id, user_id):
        from django.contrib.auth.models import User
        from .models import Group, GroupReadState
        from django.utils import timezone

        group = Group.objects.get(id=group_id)
        user = User.objects.get(id=user_id)

        read_state, _ = GroupReadState.objects.get_or_create(
            group=group,
            user=user
        )

        # Only update if at least 1 second passed
        now = timezone.now()

        if not read_state.last_read_at or (now - read_state.last_read_at).total_seconds() > 1:
            read_state.last_read_at = now
            read_state.save(update_fields=["last_read_at"])

    
    @database_sync_to_async
    def get_group_member_ids(self, group_id, exclude_user_id):
        from .models import Group

        group = Group.objects.get(id=group_id)

        return list(
            group.members
            .exclude(id=exclude_user_id)
            .values_list("id", flat=True)
        )


    # @database_sync_to_async
    # def init_group_state(self):
    #     ensure_group_read_state(self.group,self.user)
    # @database_sync_to_async
    # def mark_group_read(self):
    #     from .models import GroupReadState
    #     GroupReadState.objects.update_or_create(
    #         group=self.group,
    #         user=self.user,
    #         defaults={"last_read_at":timezone.now()}
    #     )
    # @database_sync_to_async
    # def get_group_member_ids(self):
    #     return list(
    #         self.group.members
    #         .exclude(id=self.user.id)
    #         .values_list("id", flat=True)
    #     )

    
    # @database_sync_to_async
    # def create_notification_db(self,**kwargs):
    #     from chat.notifications.services import create_notification
    #     return create_notification(**kwargs)
    # @database_sync_to_async
    # def handle_notification_db(self, notification_id):
    #     handle_notification(notification_id)   

class UserNotificationConsumer(AsyncWebsocketConsumer):

    async def connect(self):
        self.user = self.scope["user"]

        if self.user.is_anonymous:
            await self.close()
            return

        # unique group per user
        self.user_group = f"user_{self.user.id}"

        await self.channel_layer.group_add(
            self.user_group,
            self.channel_name
        )
        mark_user_connected(self.user.id)
        group_ids = await self.get_user_group_ids()
        for gid in group_ids:
            await self.channel_layer.group_add(
                f"group_inbox_{gid}",
                self.channel_name
            )
        await self.accept()

    async def disconnect(self, close_code):
        if hasattr(self, "user") and self.user.is_authenticated:
            mark_user_disconnected(self.user.id)

        await self.channel_layer.group_discard(
            self.user_group,
            self.channel_name
        )

    async def group_created(self, event):
        """
        This will be triggered later from HTTP API
        """
        await self.send(text_data=json.dumps({
            "type": "group_created",
            "group": event["group"]
        }))
    
    async def inbox_update(self, event):
        await self.send(text_data=json.dumps({
            "type": "inbox_update",
            "data": event
        }))
    # async def inbox_update(self, event):
    #     await self.send(text_data=json.dumps({
    #         "type": "inbox_update",
    #         "conversation_id": event["conversation_id"],
    #         "last_message": event["last_message"],
    #         "unread_count": event["unread_count"],
    #         "chat_type": event["chat_type"],
    #     }))

    async def group_inbox_update(self, event):
        await self.send(json.dumps({
            "type": "inbox_update",
            "chat_type": "group",
            "group_id": event["group_id"],
            "group_name": event["group_name"],
            "sender": event["sender"],
            "message": event["message"],
            "timestamp": event["timestamp"],
        }))
    @database_sync_to_async
    def get_user_group_ids(self):
        return list(
            Group.objects
            .filter(members=self.user)
            .values_list("id", flat=True)
        )
    async def group_updated(self, event):
        await self.send(text_data=json.dumps({
            "type": "group_updated",
            "group": event["group"]
        }))

    async def group_deleted(self, event):
        await self.send(text_data=json.dumps({
            "type": "group_deleted",
            "group_id": event["group_id"]
        }))

    # async def push_notification(self, event):
    #     await self.send(text_data=json.dumps({
    #         "type": "notification",
    #         "notification": event["notification"],
    #     }))