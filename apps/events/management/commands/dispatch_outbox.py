# SPDX-License-Identifier: Apache-2.0
"""Drain the transactional outbox to Kafka by hand.

    python manage.py dispatch_outbox [--batch-size N]

Same dispatcher as the Celery beat pump (`apps.events.tasks.dispatch_outbox`).
Honest output only: counts reflect broker acks; dead rows carry their real
error in `last_error` and are produced to the DLQ topic.
"""
from __future__ import annotations

from django.core.management.base import BaseCommand

from apps.events.dispatcher import dispatch_pending


class Command(BaseCommand):
    help = "Publish due OutboxEvent rows to Kafka (at-least-once; consumers dedupe by event id)."

    def add_arguments(self, parser):
        parser.add_argument(
            "--batch-size",
            dest="batch_size",
            type=int,
            default=None,
            help="Max rows per run (default: SOMA_OUTBOX_BATCH_SIZE)",
        )

    def handle(self, *args, **options):
        result = dispatch_pending(batch_size=options["batch_size"])
        self.stdout.write(
            f"published={result.published} retried={result.retried} dead={result.dead}"
        )
        if result.dead:
            self.stderr.write(
                self.style.WARNING(
                    f"{result.dead} event(s) dead-lettered — inspect the outbox rows "
                    "(status=dead) and the soma.events.dlq topic."
                )
            )
