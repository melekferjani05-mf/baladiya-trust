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

def test_multiple_projects_limited_budget(skill):
    projects = {
        "ROADS": [10] * 10,
        "LIGHTING": [20] * 5,
        "WASTE": [50] * 2
    }

    result = skill.allocate_budget(projects, 700)

    assert result["projects_count"] == 3
    assert result["total_requested_matching"] == 1400
    assert result["total_allocated_matching"] == 700
    assert result["remaining_budget"] == 0
    assert result["budget_limited"] is True

    assert result["projects"]["ROADS"]["approved_matching"] == 450
    assert result["projects"]["LIGHTING"]["approved_matching"] == 200
    assert result["projects"]["WASTE"]["approved_matching"] == 50


def test_multiple_projects_sufficient_budget(skill):
    projects = {
        "ROADS": [10] * 10,
        "LIGHTING": [20] * 5,
        "WASTE": [50] * 2
    }

    result = skill.allocate_budget(projects, 2000)

    assert result["total_allocated_matching"] == 1400
    assert result["remaining_budget"] == 600
    assert result["budget_limited"] is False


def test_multiple_projects_zero_budget(skill):
    projects = {
        "ROADS": [10] * 10,
        "LIGHTING": [20] * 5
    }

    result = skill.allocate_budget(projects, 0)

    assert result["total_allocated_matching"] == 0
    assert result["remaining_budget"] == 0
    assert result["budget_limited"] is True


def test_no_projects(skill):
    result = skill.allocate_budget({}, 1000)

    assert result["projects_count"] == 0
    assert result["total_allocated_matching"] == 0
    assert result["remaining_budget"] == 1000
    assert result["budget_limited"] is False


def test_multiple_projects_negative_budget(skill):
    with pytest.raises(ValueError):
        skill.allocate_budget({"ROADS": [10, 20]}, -100)


def test_budget_never_exceeded(skill):
    projects = {
        "ROADS": [10] * 10,
        "LIGHTING": [20] * 5,
        "WASTE": [50] * 2
    }

    result = skill.allocate_budget(projects, 333.33)

    assert result["total_allocated_matching"] <= 333.33
    assert result["remaining_budget"] >= 0

# Baladiya-Trust - Technical responsibilities: Melek Ferjani
