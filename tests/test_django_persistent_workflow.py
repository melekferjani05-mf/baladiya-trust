
import pytest
from unittest.mock import Mock

from agent.baladiya_django_persistent_demo import (
    load_proposal_state,
    publish_result,
)


@pytest.fixture
def state():
    return {
        "thread_id": "test-persistent-001",
        "project_id": "2",
        "parsed_proposal": {"category": "ROADS"},
        "funding_result": {
            "data_source": "DJANGO_REST_API",
            "total_allocated_matching": 1500,
        },
        "policy_report": {"compliant": True},
        "anomaly_report": {"status": "NOT_CHECKED"},
    }


def test_load_proposal_state():
    client = Mock()

    client.get_proposal.return_value = {
        "id": 2,
        "municipality": 1,
        "description": "Repair the road",
        "quantity": 100,
        "location": "Thala",
    }

    client.get_municipalities.return_value = [
        {"id": 1, "name": "Kasserine"}
    ]

    client.get_existing_proposals.return_value = [
        {"id": "1"},
        {"id": "2"},
    ]

    client.get_contributions.return_value = [
        1000, 1000, 1000
    ]

    result = load_proposal_state(
        client, 2, "test-thread"
    )

    assert result["municipality"] == "Kasserine"
    assert result["project_id"] == "2"
    assert result["existing_proposals"] == [{"id": "1"}]
    assert sum(result["contributions"]) == 3000


def test_publish_new_result(state):
    client = Mock()
    client._list.return_value = []
    client.save_workflow_result.return_value = {
        "id": 1,
        "human_decision": "PENDING",
    }

    result = publish_result(client, state)

    assert result["human_decision"] == "PENDING"
    client.save_workflow_result.assert_called_once()


def test_existing_result_not_duplicated(state):
    client = Mock()

    client._list.return_value = [{
        "proposal": 2,
        "funding_result": state["funding_result"],
        "human_decision": "APPROVED",
    }]

    result = publish_result(client, state)

    assert result["human_decision"] == "APPROVED"
    client.save_workflow_result.assert_not_called()


def test_noncompliant_result_rejected(state):
    client = Mock()
    state["policy_report"]["compliant"] = False

    with pytest.raises(
        RuntimeError, match="Policy validation failed"
    ):
        publish_result(client, state)

    client.save_workflow_result.assert_not_called()


def test_simulated_source_rejected(state):
    client = Mock()
    state["funding_result"]["data_source"] = "SIMULATED"

    with pytest.raises(
        RuntimeError, match="Unexpected funding source"
    ):
        publish_result(client, state)


def test_funding_mismatch_rejected(state):
    client = Mock()

    client._list.return_value = [{
        "proposal": 2,
        "funding_result": {
            "total_allocated_matching": 9000
        },
    }]

    with pytest.raises(
        RuntimeError, match="Funding result mismatch"
    ):
        publish_result(client, state)


def test_proposal_mismatch_rejected(state):
    client = Mock()

    client._list.return_value = [{
        "proposal": 99,
        "funding_result": state["funding_result"],
    }]

    with pytest.raises(
        RuntimeError, match="Proposal mismatch"
    ):
        publish_result(client, state)

# Baladiya-Trust - Technical responsibilities: Gmati Chaim, Melek Ferjani
