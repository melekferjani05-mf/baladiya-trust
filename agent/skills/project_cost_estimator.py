
from dataclasses import dataclass
from decimal import Decimal


@dataclass
class ProjectCostEstimator:

    def estimate(self, category: str,
                 quantity: float) -> dict:

        rates = {
            "ROADS": {
                "unit": "m2",
                "unit_price": 45
            },
            "LIGHTING": {
                "unit": "lampadaire",
                "unit_price": 850
            },
            "WASTE": {
                "unit": "poubelle",
                "unit_price": 250
            },
            "EDUCATION": {
                "unit": "m2",
                "unit_price": 120
            }
        }

        category = category.strip().upper()

        if category not in rates:
            raise ValueError("Unsupported project category")

        qty = Decimal(str(quantity))

        if not qty.is_finite() or qty <= 0:
            raise ValueError("Quantity must be positive")

        if category in ("LIGHTING", "WASTE"):
            if qty != qty.to_integral_value():
                raise ValueError("Quantity must be an integer")

        rate = rates[category]

        estimated_cost = (
            qty * Decimal(str(rate["unit_price"]))
        ).quantize(Decimal("0.001"))

        return {
            "category": category,
            "quantity": float(qty),
            "unit": rate["unit"],
            "unit_price": rate["unit_price"],
            "estimated_cost": float(estimated_cost),
            "currency": "TND",
            "estimation_method": "SIMULATED_UNIT_COST",
            "requires_human_review": True
        }


# Baladiya-Trust - Technical responsibilities: Melek Ferjani
