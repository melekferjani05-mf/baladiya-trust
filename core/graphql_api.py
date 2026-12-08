from rest_framework.decorators import (
    api_view,
    authentication_classes,
    permission_classes,
)
from rest_framework.permissions import IsAuthenticated
from rest_framework_simplejwt.authentication import JWTAuthentication
from rest_framework.response import Response

from backend.tunisovereign_core.schema_graphql import schema


@api_view(["POST"])
@authentication_classes([JWTAuthentication])
@permission_classes([IsAuthenticated])
def graphql_endpoint(request):

    if request.user.role not in (
        "NATIONAL_ADMIN",
        "REGIONAL_AUDITOR",
        "AGENT_SERVICE",
    ):
        return Response(
            {"errors": [{"message": "Access denied."}]},
            status=403,
        )

    query = request.data.get("query")
    variables = request.data.get("variables")
    operation_name = request.data.get("operationName")

    if not isinstance(query, str) or not query.strip():
        return Response(
            {"errors": [{"message": "GraphQL query required."}]},
            status=400,
        )

    if variables is not None and not isinstance(variables, dict):
        return Response(
            {"errors": [{"message": "Invalid variables."}]},
            status=400,
        )

    if operation_name is not None and not isinstance(operation_name, str):
        return Response(
            {"errors": [{"message": "Invalid operation name."}]},
            status=400,
        )

    result = schema.execute_sync(
        query,
        variable_values=variables,
        operation_name=operation_name,
        context_value={"request": request},
    )

    response = {"data": result.data}

    if result.errors:
        response["errors"] = [
            error.formatted for error in result.errors
        ]

    return Response(response)

# Baladiya-Trust - Technical responsibilities: Mohamed Khalil Jbali
