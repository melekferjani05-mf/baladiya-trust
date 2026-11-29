import pytest
from agent.skills.quadratic_funding import QuadraticFundingMathSkill


@pytest.fixture
def skill():
    return QuadraticFundingMathSkill()


def test_single_contributor(skill):
    result = skill.execute([100], 5000)

    assert result["contributors_count"] == 1
    assert result["quadratic_funding"] == 100
    assert result["approved_matching"] == 0
    assert result["total_funding"] == 100


def test_multiple_contributors(skill):
    result = skill.execute([10] * 10, 5000)

    assert result["contributors_count"] == 10
    assert result["total_contributions"] == 100
    assert result["quadratic_funding"] == 1000
    assert result["approved_matching"] == 900
    assert result["remaining_budget"] == 4100
    assert result["budget_limited"] is False


def test_insufficient_budget(skill):
    result = skill.execute([10] * 10, 500)

    assert result["requested_matching"] == 900
    assert result["approved_matching"] == 500
    assert result["total_funding"] == 600
    assert result["remaining_budget"] == 0
    assert result["budget_limited"] is True


def test_zero_budget(skill):
    result = skill.execute([10] * 10, 0)

    assert result["approved_matching"] == 0
    assert result["total_funding"] == 100
    assert result["budget_limited"] is True


def test_no_contributions(skill):
    result = skill.execute([], 5000)

    assert result["contributors_count"] == 0
    assert result["total_funding"] == 0
    assert result["remaining_budget"] == 5000


def test_negative_contribution(skill):
    with pytest.raises(ValueError):
        skill.execute([100, -20], 5000)


def test_negative_budget(skill):
    with pytest.raises(ValueError):
        skill.execute([100], -500)
