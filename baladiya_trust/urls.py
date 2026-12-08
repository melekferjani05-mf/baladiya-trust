from django.contrib import admin
from django.urls import path, include
from rest_framework_simplejwt.views import TokenRefreshView
from core.views import RegisterView, LoginView

from core.graphql_api import graphql_endpoint

from core.sse_api import telemetry_events

urlpatterns = [
    path(
        "events/telemetry/",
        telemetry_events,
        name="telemetry-events"
    ),
    path("graphql/", graphql_endpoint, name="graphql"),
    path("admin/", admin.site.urls),
    path("api/auth/register/", RegisterView.as_view(), name="register"),
    path("api/auth/login/", LoginView.as_view(), name="login"),
    path("api/auth/refresh/", TokenRefreshView.as_view(), name="refresh"),
    path("api/v1/", include("core.urls")),
]

# Baladiya-Trust - Technical responsibilities: Gmati Chaim, Mohamed Khalil Jbali
