import pytest
from agent.skills.darja_proposal_clusterer import DarjaProposalClustererSkill


@pytest.fixture
def skill():
    return DarjaProposalClustererSkill()


def test_roads_proposal(skill):
    result = skill.execute("Nheb nsalla7 el kayes")
    assert result["category"] == "ROADS"


def test_lighting_proposal(skill):
    result = skill.execute("E dhaw ma yekhdemch")
    assert result["category"] == "LIGHTING"


def test_waste_proposal(skill):
    result = skill.execute("Fama barcha zebla fel houma")
    assert result["category"] == "WASTE"


def test_education_proposal(skill):
    result = skill.execute("Nheb nsalla7 el madrassa")
    assert result["category"] == "EDUCATION"


def test_french_proposal(skill):
    result = skill.execute("Il faut réparer la route")
    assert result["category"] == "ROADS"


def test_arabic_proposal(skill):
    result = skill.execute("نحب نصلح الطريق")
    assert result["category"] == "ROADS"


def test_unknown_proposal(skill):
    result = skill.execute("Nheb espace vert")
    assert result["category"] == "OTHER"


def test_empty_proposal(skill):
    with pytest.raises(ValueError):
        skill.execute("")


from unittest.mock import Mock
from groq import GroqError



def mock_groq_response(content):
    client = Mock()

    choice = Mock()
    choice.message.content = content

    client.chat.completions.create.return_value.choices = [
        choice
    ]

    return client


def test_semantic_classification(skill):
    client = mock_groq_response(
        '{"category": "ROADS", '
        '"summary_fr": "Réparation des nids-de-poule", '
        '"intent": "ROAD_REPAIR"}'
    )

    result = skill.execute_semantic(
        "Kol mara nokhrej bel karhba net3adheb mel 7ofra",
        client=client
    )

    assert result["category"] == "ROADS"
    assert result["analysis_method"] == "GROQ_LLM"
    assert result["fallback_used"] is False


def test_api_unavailable_fallback(skill):
    client = Mock()

    client.chat.completions.create.side_effect = (
        GroqError("API unavailable")
    )

    result = skill.execute_semantic(
        "Nheb nsalla7 el kayes",
        client=client
    )

    assert result["category"] == "ROADS"
    assert result["analysis_method"] == "KEYWORD_FALLBACK"
    assert result["fallback_used"] is True


def test_invalid_json_fallback(skill):
    client = mock_groq_response("Invalid JSON")

    result = skill.execute_semantic(
        "E dhaw ma yekhdemch",
        client=client
    )

    assert result["category"] == "LIGHTING"
    assert result["fallback_used"] is True


def test_invalid_category_fallback(skill):
    client = mock_groq_response(
        '{"category": "INVALID_CATEGORY", '
        '"summary_fr": "Collecte des déchets", '
        '"intent": "WASTE_COLLECTION"}'
    )

    result = skill.execute_semantic(
        "Fama barcha zebla",
        client=client
    )

    assert result["category"] == "WASTE"
    assert result["fallback_used"] is True


def test_missing_response_fields(skill):
    client = mock_groq_response(
        '{"category": "ROADS"}'
    )

    result = skill.execute_semantic(
        "Nheb nsalla7 el kayes",
        client=client
    )

    assert result["fallback_used"] is True


def test_semantic_empty_proposal(skill):
    client = Mock()

    with pytest.raises(ValueError):
        skill.execute_semantic("", client=client)

    client.chat.completions.create.assert_not_called()

def test_progressive_context_in_groq_prompt():

    from unittest.mock import Mock

    from agent.skill_context_loader import SkillContextLoader
    from agent.skills.darja_proposal_clusterer import (
        DarjaProposalClustererSkill
    )

    client = Mock()

    choice = Mock()

    choice.message.content = (
        '{"category": "ROADS", '
        '"summary_fr": "Reparation des routes", '
        '"intent": "repair"}'
    )

    client.chat.completions.create.return_value.choices = [
        choice
    ]

    result = DarjaProposalClustererSkill().execute_semantic(
        "Fama barcha 7ofrat fel kayes",
        "Kasserine",
        client=client
    )

    arguments = (
        client.chat.completions.create.call_args.kwargs
    )

    messages = arguments["messages"]

    system_prompt = messages[0]["content"]

    loader = SkillContextLoader()

    assert loader.load_global_context() in system_prompt

    assert loader.activate_skill(
        "darja-proposal-clusterer"
    ) in system_prompt

    assert loader.activate_skill(
        "quadratic-funding"
    ) not in system_prompt

    assert messages[0]["role"] == "system"

    assert messages[1]["role"] == "user"

    assert messages[1]["content"] == (
        "Fama barcha 7ofrat fel kayes"
    )

    assert result["category"] == "ROADS"

    assert result["fallback_used"] is False


# Baladiya-Trust - Technical responsibilities: Melek Ferjani
