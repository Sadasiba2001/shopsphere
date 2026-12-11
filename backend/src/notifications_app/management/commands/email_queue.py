import uuid

from django.core.management.base import BaseCommand, CommandError

from src.common.exceptions import ServiceUnavailableError
from src.notifications_app.services.email_queue_admin_service import EmailQueueAdminService

DEFAULT_DEAD_LETTER_LIMIT = 50


class Command(BaseCommand):
    help = "Inspect the email queue and requeue dead-lettered emails."

    def add_arguments(self, parser):
        actions = parser.add_subparsers(dest="action", required=True)
        actions.add_parser("status", help="Show outbox and Redis counts.")
        dead = actions.add_parser("dead", help="List dead-lettered emails without their content.")
        dead.add_argument("--limit", type=int, default=DEFAULT_DEAD_LETTER_LIMIT)
        requeue = actions.add_parser("requeue", help="Send failed emails again.")
        requeue.add_argument("--all", action="store_true", help="Requeue every failed email.")
        requeue.add_argument("message_ids", nargs="*", type=uuid.UUID, help="Outbox message IDs to requeue.")

    def handle(self, *args, **options):
        service = EmailQueueAdminService()
        if options["action"] == "status":
            self._status(service)
            return
        try:
            if options["action"] == "dead":
                self._dead(service, options["limit"])
            else:
                self._requeue(service, None if options["all"] else options["message_ids"])
        except ServiceUnavailableError as error:
            raise CommandError(error.message) from error

    def _status(self, service):
        status = service.status()
        self.stdout.write(f"Queue enabled: {status.enabled}")
        for name, count in status.outbox.items():
            self.stdout.write(f"Outbox {name}: {count}")
        if status.redis is not None:
            for name, count in vars(status.redis).items():
                self.stdout.write(f"Redis {name}: {count}")
        elif status.enabled:
            self.stdout.write("Redis: unavailable")

    def _dead(self, service, limit):
        letters = service.dead_letters(limit)
        for letter in letters:
            self.stdout.write(
                f"{letter.entry_id}  {letter.message_id}  {letter.event_type}  "
                f"attempts={letter.attempts}  {letter.last_error}"
            )
        self.stdout.write(f"{len(letters)} dead-lettered email(s).")

    def _requeue(self, service, message_ids):
        if message_ids is not None and not message_ids:
            raise CommandError("Give one or more message IDs, or --all.")
        requeued = service.requeue(message_ids)
        self.stdout.write(f"Requeued {len(requeued)} email(s). The worker will send them again.")
