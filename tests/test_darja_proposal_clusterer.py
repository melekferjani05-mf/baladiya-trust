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
