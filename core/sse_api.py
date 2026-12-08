from django.http import StreamingHttpResponse

from rest_framework.decorators import (
    api_view,
    authentication_classes,
    permission_classes,
)
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework_simplejwt.authentication import JWTAuthentication

from dashboard.sse_server import generate_sse_events


from rest_framework.negotiation import DefaultContentNegotiation
from rest_framework.decorators import content_negotiation_class, renderer_classes
from rest_framework.renderers import JSONRenderer


class SSEContentNegotiation(DefaultContentNegotiation):

    def select_renderer(self, request, renderers, format_suffix=None):

        if "text/event-stream" in request.headers.get("Accept", ""):
            return renderers[0], renderers[0].media_type

        return super().select_renderer(
            request, renderers, format_suffix
        )


@api_view(["GET"])
@renderer_classes([JSONRenderer])
@content_negotiation_class(SSEContentNegotiation)
@authentication_classes([JWTAuthentication])
@permission_classes([IsAuthenticated])
def telemetry_events(request):

    if request.user.role not in (
        "NATIONAL_ADMIN",
        "REGIONAL_AUDITOR",
        "AGENT_SERVICE"
    ):
        return Response(
            {"error": "Access denied."},
            status=403
        )

    raw_cursor = request.headers.get(
        "Last-Event-ID"
    )

    if raw_cursor is None:
        raw_cursor = request.query_params.get("after_id")

    try:
        cursor = int(raw_cursor) if raw_cursor is not None else None

        if cursor is not None and not 0 <= cursor <= 9223372036854775807:
            raise ValueError()

    except (ValueError, TypeError):
        return Response(
            {"error": "Invalid event cursor."},
            status=400
        )

    response = StreamingHttpResponse(
        generate_sse_events(request.user, cursor),
        content_type="text/event-stream"
    )

    response["Cache-Control"] = "no-cache, no-store"
    response["X-Accel-Buffering"] = "no"

    return response

# Baladiya-Trust - Technical responsibilities: Mohamed Khalil Jbali
