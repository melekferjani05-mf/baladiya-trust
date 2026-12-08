import json
import time

from django.db import close_old_connections
from django.db.models import Max


def encode_event(event_type, payload, event_id=None):

    lines = []

    if event_id is not None:
        lines.append(f"id: {event_id}")

    lines.append(f"event: {event_type}")

    lines.append(
        "data: " + json.dumps(
            payload,
            ensure_ascii=True
        )
    )

    return "\n".join(lines) + "\n\n"


def generate_sse_events(user, after_id=None):

    from core.models import ChantierTelemetryReading

    if not user.is_authenticated:
        raise PermissionError("Authentication required.")

    if user.role not in (
        "NATIONAL_ADMIN",
        "REGIONAL_AUDITOR",
        "AGENT_SERVICE"
    ):
        raise PermissionError("Access denied.")

    queryset = ChantierTelemetryReading.objects.all()

    if user.role == "REGIONAL_AUDITOR":
        queryset = queryset.filter(
            governorate__iexact=user.governorate
        )

    cursor = (
        queryset.aggregate(last_id=Max("id"))["last_id"] or 0
        if after_id is None
        else int(after_id)
    )

    if cursor < 0:
        raise ValueError("Invalid event cursor.")

    deadline = time.monotonic() + 30

    try:

        yield encode_event(
            "connected",
            {"status": "CONNECTED", "last_id": cursor},
            cursor
        )

        while time.monotonic() < deadline:

            close_old_connections()

            readings = list(
                queryset.filter(
                    id__gt=cursor
                ).order_by("id")[:100]
            )

            for item in readings:

                payload = {
                    "reading_id": item.pk,
                    "chantier_code": item.chantier_code,
                    "governorate": item.governorate,
                    "is_anomaly": item.is_anomaly,
                    "anomaly_type": item.anomaly_type,
                    "severity": item.severity,
                    "packet": item.packet,
                    "data_source": item.data_source,
                    "received_at": item.received_at.isoformat()
                }

                cursor = item.pk

                yield encode_event(
                    "telemetry",
                    payload,
                    cursor
                )

            if not readings:
                yield ": heartbeat\n\n"
                time.sleep(2)

    finally:
        close_old_connections()

# Baladiya-Trust - Technical responsibilities: Mohamed Khalil Jbali
