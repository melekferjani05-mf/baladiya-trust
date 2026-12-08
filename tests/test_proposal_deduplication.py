
import pytest
from unittest.mock import Mock
from groq import GroqError

from agent.skills.proposal_deduplication import ProposalDeduplicator


@pytest.fixture
def deduplicator():
    return ProposalDeduplicator()


@pytest.fixture
def proposals():
    a = {
        "id": "P001",
        "municipality": "Kasserine",
        "category": "ROADS",
        "location": "Rue de la Liberté",
        "original_text": "Fama 7ofra kbira fel kayes"
    }

    b = {
        "id": "P002",
        "municipality": "Kasserine",
        "category": "ROADS",
        "location": "Rue de la Liberté",
        "original_text": "Il faut réparer le nid-de-poule"
    }

    return a, b


def mock_groq_response(content):
    client = Mock()
    choice = Mock()
    choice.message.content = content
    client.chat.completions.create.return_value.choices = [choice]

    return client


def test_potential_duplicate(deduplicator, proposals):
    a, b = proposals

    client = mock_groq_response(
        '{"same_problem": true, "uncertain": false, '
        '"reason": "Même nid-de-poule"}'
    )

    result = deduplicator.compare(a, b, client=client)

    assert result["is_potential_duplicate"] is True
    assert result["requires_human_review"] is True
    assert result["analysis_method"] == "GROQ_LLM"


def test_different_location(deduplicator, proposals):
    a, b = proposals
    b["location"] = "Avenue Habib Bourguiba"
    client = Mock()

    result = deduplicator.compare(a, b, client=client)

    assert result["is_potential_duplicate"] is False
    assert result["reason"] == "Different location"

    client.chat.completions.create.assert_not_called()


def test_different_municipality(deduplicator, proposals):
    a, b = proposals
    b["municipality"] = "Gafsa"
    client = Mock()

    result = deduplicator.compare(a, b, client=client)

    assert result["is_potential_duplicate"] is False
    assert result["reason"] == "Different municipality"

    client.chat.completions.create.assert_not_called()


def test_different_category(deduplicator, proposals):
    a, b = proposals
    b["category"] = "LIGHTING"
    client = Mock()

    result = deduplicator.compare(a, b, client=client)

    assert result["is_potential_duplicate"] is False
    assert result["reason"] == "Different category"

    client.chat.completions.create.assert_not_called()


def test_missing_location(deduplicator, proposals):
    a, b = proposals
    b["location"] = ""
    client = Mock()

    result = deduplicator.compare(a, b, client=client)

    assert result["requires_human_review"] is True
    assert result["reason"] == "Missing location"

    client.chat.completions.create.assert_not_called()


def test_different_problem_same_location(deduplicator, proposals):
    a, b = proposals
    b["original_text"] = "Il faut construire un rond-point"

    client = mock_groq_response(
        '{"same_problem": false, "uncertain": false, '
        '"reason": "Deux travaux différents"}'
    )

    result = deduplicator.compare(a, b, client=client)

    assert result["is_potential_duplicate"] is False
    assert result["requires_human_review"] is False


def test_uncertain_analysis(deduplicator, proposals):
    a, b = proposals

    client = mock_groq_response(
        '{"same_problem": false, "uncertain": true, '
        '"reason": "Informations insuffisantes"}'
    )

    result = deduplicator.compare(a, b, client=client)

    assert result["requires_human_review"] is True


def test_api_unavailable(deduplicator, proposals):
    a, b = proposals

    client = Mock()
    client.chat.completions.create.side_effect = GroqError(
        "API unavailable"
    )

    result = deduplicator.compare(a, b, client=client)

    assert result["requires_human_review"] is True
    assert result["analysis_method"] == "MANUAL_REVIEW"


def test_invalid_json(deduplicator, proposals):
    a, b = proposals
    client = mock_groq_response("Invalid JSON")

    result = deduplicator.compare(a, b, client=client)

    assert result["requires_human_review"] is True
    assert result["analysis_method"] == "MANUAL_REVIEW"


def test_location_normalization(deduplicator, proposals):
    a, b = proposals

    b["location"] = "  RUE DE LA LIBERTE  "

    client = mock_groq_response(
        '{"same_problem": true, "uncertain": false, '
        '"reason": "Même problème"}'
    )

    result = deduplicator.compare(a, b, client=client)

    assert result["is_potential_duplicate"] is True
    assert result["analysis_method"] == "GROQ_LLM"

# Baladiya-Trust - Technical responsibilities: Melek Ferjani
