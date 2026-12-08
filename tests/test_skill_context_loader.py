
import pytest

from agent.skill_context_loader import SkillContextLoader


def test_global_context_loading():

    loader = SkillContextLoader()

    context = loader.load_global_context()

    assert "Baladiya-Trust" in context
    assert len(context) > 0
    assert loader.get_loaded_skills() == []


def test_skill_discovery():

    loader = SkillContextLoader()

    registry = loader.discover_skills()

    assert "darja-proposal-clusterer" in registry
    assert "quadratic-funding" in registry

    for skill in registry.values():
        assert skill["name"]
        assert skill["description"]
        assert skill["path"]

    assert loader.get_loaded_skills() == []


def test_progressive_skill_activation():

    loader = SkillContextLoader()

    loader.discover_skills()

    assert loader.get_loaded_skills() == []

    darja_context = loader.activate_skill(
        "darja-proposal-clusterer"
    )

    assert "DarjaProposalClustererSkill" in darja_context

    assert loader.get_loaded_skills() == [
        "darja-proposal-clusterer"
    ]

    funding_context = loader.activate_skill(
        "quadratic-funding"
    )

    assert "QuadraticFundingMathSkill" in funding_context

    assert loader.get_loaded_skills() == [
        "darja-proposal-clusterer",
        "quadratic-funding"
    ]


def test_skill_context_cache():

    loader = SkillContextLoader()

    first = loader.activate_skill(
        "darja-proposal-clusterer"
    )

    second = loader.activate_skill(
        "darja-proposal-clusterer"
    )

    assert first == second

    assert loader.get_loaded_skills() == [
        "darja-proposal-clusterer"
    ]


def test_unknown_skill():

    loader = SkillContextLoader()

    with pytest.raises(ValueError):
        loader.activate_skill("unknown-skill")

# Baladiya-Trust - Technical responsibilities: Melek Ferjani
