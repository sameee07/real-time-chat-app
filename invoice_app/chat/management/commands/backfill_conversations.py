from django.core.management.base import BaseCommand
from django.db import transaction

from chat.models import Message, Conversation
from chat.utils import get_or_create_conversation


class Command(BaseCommand):
    help = "Backfill conversation_id for existing 1-to-1 messages"

    def handle(self, *args, **options):
        messages = Message.objects.filter(conversation__isnull=True)

        total = messages.count()
        self.stdout.write(f"Found {total} messages to backfill")

        with transaction.atomic():
            for msg in messages.select_related("sender", "receiver"):
                conversation = get_or_create_conversation(
                    msg.sender,
                    msg.receiver
                )
                msg.conversation = conversation
                msg.save(update_fields=["conversation"])

        self.stdout.write(self.style.SUCCESS("Backfill completed successfully"))
