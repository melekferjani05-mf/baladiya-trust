import os
import json
import time

from pathlib import Path
from django.core.management.base import BaseCommand, CommandError
from django.db.models import Max

from core.models import ChantierTelemetryReading, AgentWorkflowResult
from core.n8n_client import notify_critical_anomaly, notify_blockchain_receipt


class Command(BaseCommand):

    help = "Forward new critical telemetry events to n8n."

    def add_arguments(self, parser):

        parser.add_argument(
            "--cursor-file",
            required=True
        )

    def handle(self, *args, **options):

        if not os.getenv("BALADIYA_N8N_SECRET"):
            raise CommandError("Missing n8n secret.")

        cursor_file = Path(options["cursor_file"])
        cursor_file.parent.mkdir(
            parents=True,
            exist_ok=True
        )

        def save_cursor(value):

            temporary = cursor_file.with_suffix(".tmp")
            temporary.write_text(
                str(value), encoding="utf-8"
            )
            temporary.replace(cursor_file)

        if cursor_file.exists():

            cursor = int(
                cursor_file.read_text(encoding="utf-8")
            )

        else:

            cursor = (
                ChantierTelemetryReading.objects.aggregate(
                    last_id=Max("id")
                )["last_id"] or 0
            )

            save_cursor(cursor)

        self.stdout.write(
            self.style.SUCCESS(
                "n8n notification worker started"
            )
        )

        self.stdout.write(f"Starting cursor: {cursor}")


        receipt_file = cursor_file.with_name(
            "n8n_blockchain_notified.json"
        )

        notified = set()

        if receipt_file.exists():
            notified = set(json.loads(
                receipt_file.read_text(encoding="utf-8")
            ))

        def save_notified():
            temporary = receipt_file.with_suffix(".tmp")
            temporary.write_text(
                json.dumps(sorted(notified)),
                encoding="utf-8"
            )
            temporary.replace(receipt_file)

        def process_blockchain_receipts():

            results = AgentWorkflowResult.objects.exclude(
                tx_hash__isnull=True
            ).exclude(tx_hash="").order_by("id")

            for result in results:

                if result.tx_hash in notified:
                    continue

                status = notify_blockchain_receipt(result)

                if status is None:
                    continue

                notified.add(result.tx_hash)
                save_notified()

                self.stdout.write(
                    self.style.SUCCESS(
                        f"BLOCKCHAIN ALERT ACCEPTED: "
                        f"{result.tx_hash} | HTTP {status}"
                    )
                )

        self.stdout.write(
            "Blockchain notification monitoring enabled"
        )

        try:

            while True:

                readings = list(
                    ChantierTelemetryReading.objects.filter(
                        id__gt=cursor
                    ).order_by("id")[:100]
                )

                for reading in readings:

                    if (
                        reading.is_anomaly
                        and reading.severity == "CRITICAL"
                    ):

                        try:
                            status = notify_critical_anomaly(
                                reading
                            )

                        except Exception as exc:
                            raise CommandError(
                                f"Notification not confirmed for "
                                f"reading {reading.pk}. "
                                f"Check n8n executions before retrying."
                            ) from exc

                        self.stdout.write(
                            self.style.SUCCESS(
                                f"ALERT ACCEPTED: "
                                f"{reading.chantier_code} | "
                                f"{reading.anomaly_type} | "
                                f"HTTP {status}"
                            )
                        )

                    save_cursor(reading.pk)
                    cursor = reading.pk

                process_blockchain_receipts()

                time.sleep(2)

        except KeyboardInterrupt:

            self.stdout.write(
                "Notification worker stopped."
            )

# Baladiya-Trust - Technical responsibilities: Mohamed Khalil Jbali
