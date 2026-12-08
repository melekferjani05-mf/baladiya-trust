import json
import requests

from dashboard.api_client import API_URL


def receive_telemetry_events(token, after_id=None):

    headers = {
        "Authorization": f"Bearer {token}",
        "Accept": "text/event-stream"
    }

    if after_id is not None:
        headers["Last-Event-ID"] = str(after_id)

    events = []
    cursor = after_id

    with requests.get(
        API_URL + "/events/telemetry/",
        headers=headers,
        stream=True,
        timeout=(5, 8),
        allow_redirects=False
    ) as response:

        response.raise_for_status()

        if response.status_code != 200:
            raise RuntimeError("Unexpected SSE response.")

        if "text/event-stream" not in response.headers.get(
            "Content-Type", ""
        ):
            raise RuntimeError("Invalid SSE content type.")

        event_type = None
        data_lines = []

        for line in response.iter_lines(
            chunk_size=1,
            decode_unicode=True
        ):

            if line.startswith(":"):
                break

            if line.startswith("event:"):
                event_type = line[6:].strip()

            elif line.startswith("data:"):
                data_lines.append(line[5:].strip())

            elif not line and data_lines:

                payload = json.loads("\n".join(data_lines))

                if event_type == "connected":
                    cursor = payload["last_id"]

                elif event_type == "telemetry":

                    events.append(payload)
                    cursor = payload["reading_id"]

                event_type = None
                data_lines = []

                if len(events) >= 100:
                    break

    return {
        "last_id": cursor,
        "events": events
    }

# Baladiya-Trust - Technical responsibilities: Mohamed Khalil Jbali
