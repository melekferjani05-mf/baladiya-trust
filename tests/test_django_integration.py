
import pytest

from agent.django_api_client import DjangoAPIClient, DjangoAPIError
from mcp_server import baladiya_mcp


class FakeDjangoClient:

    def get_municipal_budget(self, municipality, fiscal_year):
        return {
            "budget_id": 1,
            "municipality_id": 1,
            "municipality": municipality,
            "fiscal_year": fiscal_year,
            "available_amount": 50000.0,
            "total_envelope": 50000.0,
            "committed_amount": 0.0,
            "currency": "TND",
            "source": "DJANGO_REST_API",
        }

    def get_proposal(self, proposal_id):
        return {"id": proposal_id, "municipality": 1}

    def get_contributions(self, proposal_id):
        return [1000.0, 1000.0, 1000.0]


@pytest.fixture
def django_mode(monkeypatch):
    monkeypatch.setenv("BALADIYA_DATA_MODE", "DJANGO")
    monkeypatch.setenv("BALADIYA_FISCAL_YEAR", "2026")
    monkeypatch.setattr(
        baladiya_mcp, "DjangoAPIClient", FakeDjangoClient
    )


def test_django_budget(django_mode):
    result = baladiya_mcp.get_municipal_budget("Kasserine")

    assert result["available_budget"] == 50000
    assert result["data_source"] == "DJANGO_REST_API"
    assert result["requires_human_approval"] is True


def test_django_quadratic_funding(django_mode):
    result = baladiya_mcp.calculate_quadratic_funding(
        {"1": [1000, 1000, 1000]},
        "Kasserine",
    )

    assert result["data_source"] == "DJANGO_REST_API"
    assert result["projects"]["1"]["total_contributions"] == 3000
    assert result["total_allocated_matching"] == 6000
    assert result["remaining_budget"] == 44000


def test_modified_contributions_rejected(django_mode):
    with pytest.raises(ValueError, match="Contributions changed"):
        baladiya_mcp.calculate_quadratic_funding(
            {"1": [9000, 9000, 9000]},
            "Kasserine",
        )


def test_invalid_proposal_id_rejected(django_mode):
    with pytest.raises(ValueError, match="numeric proposal IDs"):
        baladiya_mcp.calculate_quadratic_funding(
            {"P001": [1000]},
            "Kasserine",
        )


def test_other_municipality_rejected(django_mode, monkeypatch):

    monkeypatch.setattr(
        FakeDjangoClient,
        "get_proposal",
        lambda self, proposal_id: {
            "id": proposal_id,
            "municipality": 2,
        },
    )

    with pytest.raises(ValueError, match="another municipality"):
        baladiya_mcp.calculate_quadratic_funding(
            {"1": [1000, 1000, 1000]},
            "Kasserine",
        )


def test_django_failure_does_not_use_simulation(
    django_mode, monkeypatch
):
    def unavailable(*args, **kwargs):
        raise DjangoAPIError("Backend unavailable")

    monkeypatch.setattr(
        FakeDjangoClient, "get_municipal_budget", unavailable
    )

    with pytest.raises(DjangoAPIError):
        baladiya_mcp.get_municipal_budget("Kasserine")


def test_simulated_mode_still_available(monkeypatch):
    monkeypatch.setenv("BALADIYA_DATA_MODE", "SIMULATED")

    result = baladiya_mcp.get_municipal_budget("Kasserine")

    assert result["data_source"] == "SIMULATED"
    assert result["available_budget"] == 50000


def test_contributions_grouped_by_citizen(monkeypatch):
    client = DjangoAPIClient()

    monkeypatch.setattr(
        client,
        "_list",
        lambda *args, **kwargs: [
            {"contributor": 1, "amount": "500"},
            {"contributor": 1, "amount": "500"},
            {"contributor": 2, "amount": "1000"},
        ],
    )

    assert client.get_contributions(1) == [1000.0, 1000.0]


def test_negative_contribution_rejected(monkeypatch):
    client = DjangoAPIClient()

    monkeypatch.setattr(
        client,
        "_list",
        lambda *args, **kwargs: [
            {"contributor": 1, "amount": "-100"},
        ],
    )

    with pytest.raises(DjangoAPIError):
        client.get_contributions(1)


def test_save_workflow_result(monkeypatch):
    client = DjangoAPIClient()
    captured = {}

    def fake_request(method, endpoint, data=None):
        captured.update(data)

        assert method == "POST"
        assert endpoint == "/api/v1/agent-results/"

        return {"id": 1, "human_decision": "PENDING"}

    monkeypatch.setattr(client, "_request", fake_request)

    result = client.save_workflow_result(
        thread_id="test-django-001",
        proposal_id=1,
        funding_result={"total_funding": 4500},
    )

    assert result["human_decision"] == "PENDING"
    assert captured["proposal"] == 1
    assert captured["thread_id"] == "test-django-001"
    assert captured["funding_result"]["total_funding"] == 4500
    assert "human_decision" not in captured


def test_authenticated_human_decision(monkeypatch):
    client = DjangoAPIClient()

    monkeypatch.setattr(
        client,
        "get_workflow_result",
        lambda thread_id: {
            "human_decision": "APPROVED",
            "decided_by": 5,
            "decided_at": "2026-12-07T11:04:56+01:00",
        },
    )

    result = client.get_human_decision("test-django-001")

    assert result["human_decision"] == "APPROVED"
    assert result["decided_by"] == 5

# Baladiya-Trust - Technical responsibilities: Gmati Chaim, Melek Ferjani
