
import pytest

from agent.skills.project_cost_estimator import ProjectCostEstimator


@pytest.fixture
def estimator():
    return ProjectCostEstimator()


def test_roads_cost(estimator):
    result = estimator.estimate("ROADS", 100)

    assert result["estimated_cost"] == 4500
    assert result["unit"] == "m2"
    assert result["currency"] == "TND"


def test_lighting_cost(estimator):
    result = estimator.estimate("LIGHTING", 10)

    assert result["estimated_cost"] == 8500
    assert result["unit"] == "lampadaire"


def test_waste_cost(estimator):
    result = estimator.estimate("WASTE", 20)

    assert result["estimated_cost"] == 5000


def test_education_cost(estimator):
    result = estimator.estimate("EDUCATION", 50)

    assert result["estimated_cost"] == 6000


def test_invalid_category(estimator):
    with pytest.raises(ValueError):
        estimator.estimate("OTHER", 100)


def test_negative_quantity(estimator):
    with pytest.raises(ValueError):
        estimator.estimate("ROADS", -10)


def test_zero_quantity(estimator):
    with pytest.raises(ValueError):
        estimator.estimate("ROADS", 0)


def test_fractional_lampadaire(estimator):
    with pytest.raises(ValueError):
        estimator.estimate("LIGHTING", 2.5)


def test_category_normalization(estimator):
    result = estimator.estimate("  roads  ", 100)

    assert result["category"] == "ROADS"
    assert result["estimated_cost"] == 4500


def test_human_review_required(estimator):
    result = estimator.estimate("ROADS", 100)

    assert result["requires_human_review"] is True
    assert result["estimation_method"] == "SIMULATED_UNIT_COST"

# Baladiya-Trust - Technical responsibilities: Melek Ferjani
