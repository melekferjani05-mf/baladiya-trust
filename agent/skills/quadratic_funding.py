
import math
from dataclasses import dataclass


@dataclass
class QuadraticFundingMathSkill:

    skill_name: str = "QuadraticFundingMathSkill"

    def execute(self, contributions: list[float],
                municipal_budget: float) -> dict:

        if not math.isfinite(municipal_budget) or municipal_budget < 0:
            raise ValueError("Invalid municipal budget")

        if any(not math.isfinite(c) or c < 0 for c in contributions):
            raise ValueError("Invalid contribution")

        positive_contributions = [
            c for c in contributions if c > 0
        ]

        total_contributions = sum(positive_contributions)

        quadratic_funding = sum(
            math.sqrt(c) for c in positive_contributions
        ) ** 2

        requested_matching = max(
            0.0,
            round(quadratic_funding - total_contributions, 2)
        )

        approved_matching = min(
            requested_matching,
            municipal_budget
        )

        total_funding = total_contributions + approved_matching

        return {
            "skill": self.skill_name,
            "contributors_count": len(positive_contributions),
            "total_contributions": round(total_contributions, 2),
            "quadratic_funding": round(quadratic_funding, 2),
            "requested_matching": requested_matching,
            "approved_matching": round(approved_matching, 2),
            "total_funding": round(total_funding, 2),
            "municipal_budget": municipal_budget,
            "remaining_budget": round(
                municipal_budget - approved_matching, 2
            ),
            "budget_limited": requested_matching > municipal_budget
        }

    def allocate_budget(self, projects: dict,
                        municipal_budget: float) -> dict:

        from decimal import Decimal, ROUND_DOWN

        if not math.isfinite(municipal_budget) or municipal_budget < 0:
            raise ValueError("Invalid municipal budget")

        budget = Decimal(str(municipal_budget)).quantize(
            Decimal("0.01"), rounding=ROUND_DOWN
        )

        results = {}

        for project_id, contributions in projects.items():
            results[project_id] = self.execute(
                contributions,
                municipal_budget
            )

        requested = {
            project_id: Decimal(str(result["requested_matching"]))
            for project_id, result in results.items()
        }

        total_requested = sum(requested.values(), Decimal("0"))

        budget_limited = total_requested > budget

        factor = (
            budget / total_requested
            if budget_limited
            else Decimal("1")
        )

        allocations = {
            project_id: (amount * factor).quantize(
                Decimal("0.01"), rounding=ROUND_DOWN
            )
            for project_id, amount in requested.items()
        }

        total_allocated = sum(allocations.values(), Decimal("0"))

        for project_id, result in results.items():
            approved = allocations[project_id]

            result["approved_matching"] = float(approved)

            result["total_funding"] = round(
                result["total_contributions"] + float(approved), 2
            )

            result["budget_limited"] = (
                approved < requested[project_id]
            )

            result.pop("remaining_budget", None)

        return {
            "skill": self.skill_name,
            "projects_count": len(projects),
            "municipal_budget": float(budget),
            "total_requested_matching": float(total_requested),
            "total_allocated_matching": float(total_allocated),
            "remaining_budget": float(budget - total_allocated),
            "budget_limited": budget_limited,
            "projects": results
        }

# Baladiya-Trust - Technical responsibilities: Melek Ferjani
