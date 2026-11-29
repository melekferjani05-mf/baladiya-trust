
from dataclasses import dataclass


@dataclass
class DarjaProposalClustererSkill:

    skill_name: str = "DarjaProposalClustererSkill"

    def execute(self, raw_text: str,
                municipality: str = "Kasserine") -> dict:

        if not raw_text.strip():
            raise ValueError("Proposal cannot be empty")

        text = raw_text.lower()

        categories = {
            "ROADS": [
                "kayes", "kayas", "kiyes", "route",
                "chaussée", "nid-de-poule", "طريق"
            ],
            "LIGHTING": [
                "dhaw", "4aw", "éclairage",
                "lampadaire", "lumière", "ضو"
            ],
            "WASTE": [
                "zebla", "zebla", "déchets",
                "poubelle", "ordures", "زبلة"
            ],
            "EDUCATION": [
                "madrassa", "école", "makteb"
                "lycée", "salle de classe", "مدرسة"
            ]
        }

        category = "OTHER"

        for name, keywords in categories.items():
            if any(keyword in text for keyword in keywords):
                category = name
                break

        return {
            "skill": self.skill_name,
            "municipality": municipality,
            "category": category,
            "original_text": raw_text,
            "cluster_key": f"{municipality.lower()}_{category.lower()}"
        }
