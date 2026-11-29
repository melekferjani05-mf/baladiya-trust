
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
