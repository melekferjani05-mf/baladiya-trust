import os

from agent.django_api_client import DjangoAPIClient, DjangoAPIError


API_URL = os.getenv(
    "BALADIYA_DASHBOARD_API_URL",
    "http://127.0.0.1:8001"
)


MUNICIPALITIES_QUERY = """
query DashboardData {
  municipalities {
    id
    name
    governorate
    budgets {
      fiscalYear
      totalEnvelope
      committedAmount
      availableAmount
    }
    proposals {
      id
      title
      description
      category
      location
      status
      estimatedCost
      votesCount
      totalContributions
      agentExecutions {
        id
        threadId
        humanDecision
        policyCompliant
        anomalyStatus
        municipalMatching
        totalFunding
        txHash
        zkReceipt {
          txHash
          zkCommitmentHash
          contractAddress
          blockNumber
          mode
          verified
          testNetworkOnly
          fundsReleased
        }
      }
    }
  }
}
"""


def login_dashboard(username, password):

    if not username or not password:
        raise DjangoAPIError("Credentials required.")

    client = DjangoAPIClient(
        base_url=API_URL,
        username=username,
        password=password
    )

    client.login()

    return client.access_token


def authenticated_client(token):

    if not token:
        raise DjangoAPIError("Authentication required.")

    client = DjangoAPIClient(base_url=API_URL)
    client.access_token = token

    return client


def execute_graphql(token, query, variables=None):

    client = authenticated_client(token)

    response = client._request(
        "POST",
        "/graphql/",
        {
            "query": query,
            "variables": variables or {}
        }
    )

    if not isinstance(response, dict):
        raise DjangoAPIError("Invalid GraphQL response.")

    if response.get("errors"):
        raise DjangoAPIError(
            "GraphQL request failed: "
            + str(response["errors"])
        )

    if not isinstance(response.get("data"), dict):
        raise DjangoAPIError("Missing GraphQL data.")

    return response["data"]


def fetch_municipalities(token):

    data = execute_graphql(
        token,
        MUNICIPALITIES_QUERY
    )

    municipalities = data.get("municipalities")

    if not isinstance(municipalities, list):
        raise DjangoAPIError("Invalid municipalities data.")

    return municipalities

# Baladiya-Trust - Technical responsibilities: Mohamed Khalil Jbali
