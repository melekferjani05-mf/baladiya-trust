---
name: quadratic-funding
description: Calculate quadratic funding and municipal matching allocations under budget constraints. Use when evaluating citizen contributions and participatory public works funding.
---

# QuadraticFundingMathSkill

## Objective

Calculate fair municipal matching allocations that
reward broad citizen participation.

## Implementation

Python module: agent/skills/quadratic_funding.py

Class: QuadraticFundingMathSkill

Methods:

- execute(contributions, municipal_budget)
- allocate_budget(projects, municipal_budget)

## Inputs

- contributions: List of individual citizen contributions.
- municipal_budget: Available municipal matching budget.
- projects: Mapping of project IDs to contribution lists.

## Mathematical Formula

Quadratic Funding:

    QF = (sum(sqrt(contribution_i))) ** 2

Requested municipal matching:

    requested_matching = max(0, QF - total_contributions)

## Execution Instructions

1. Validate contributions and available budget.
2. Calculate total citizen contributions.
3. Calculate the quadratic funding amount.
4. Determine requested municipal matching.
5. Limit allocations to the municipal budget.
6. Apply proportional allocation when multiple projects
   compete for insufficient matching funds.
7. Return the funding results to the Policy Gate.
8. Require human approval before simulated authorization.

## MCP Tool

calculate_quadratic_funding

Arguments:

- projects
- municipality

## Example

Citizen contributions:

    [10, 20, 30]

Results:

- Total citizen contributions: 60 TND
- Quadratic funding: 171.92 TND
- Requested municipal matching: 111.92 TND

## Self-Correction Policy

The LangGraph Policy Gate must verify that the final
funding does not exceed the estimated project cost.

If necessary, reduce municipal matching while
preserving citizen contributions and the original result.

The current self-correction workflow handles one project.

## Constraints

- Contributions must be finite and non-negative.
- Never exceed the municipal matching budget.
- Never invent citizen contributions.
- Each contribution must represent a distinct eligible
  citizen for the quadratic funding assumptions to hold.
- Residence verification must be integrated before
  treating contributions as verified.
- All current funding results are simulations.
- Human approval does not release real funds.

## Tests

    python -m pytest tests/test_quadratic_funding.py -v

<!-- Baladiya-Trust - Technical responsibilities: Melek Ferjani -->
