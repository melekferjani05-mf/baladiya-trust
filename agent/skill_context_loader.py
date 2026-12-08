
from pathlib import Path


PROJECT_ROOT = Path(__file__).resolve().parents[1]


class SkillContextLoader:

    def __init__(self, project_root=None):

        self.project_root = (
            Path(project_root)
            if project_root is not None
            else PROJECT_ROOT
        )

        self.skills_directory = (
            self.project_root / "agent" / "skills"
        )

        self.registry = {}
        self.loaded_skills = {}

    # ==========================
    # LEVEL 1: GLOBAL CONTEXT
    # ==========================

    def load_global_context(self) -> str:

        path = self.project_root / "AGENTS.md"

        return path.read_text(encoding="utf-8-sig")

    # ==========================
    # LEVEL 2: SKILL DISCOVERY
    # ==========================

    def discover_skills(self) -> dict:

        registry = {}

        for path in sorted(
            self.skills_directory.glob("*/SKILL.md")
        ):

            metadata = {}

            with path.open(
                "r", encoding="utf-8-sig"
            ) as file:

                if file.readline().strip() != "---":
                    raise ValueError(
                        f"Missing metadata: {path}"
                    )

                closed = False

                for line in file:

                    if line.strip() == "---":
                        closed = True
                        break

                    key, separator, value = (
                        line.partition(":")
                    )

                    if separator:
                        metadata[key.strip()] = (
                            value.strip()
                        )

                if not closed:
                    raise ValueError(
                        f"Invalid metadata: {path}"
                    )

            name = metadata.get("name")
            description = metadata.get("description")

            if not name or not description:
                raise ValueError(
                    f"Incomplete skill metadata: {path}"
                )

            if name != path.parent.name:
                raise ValueError(
                    f"Skill name mismatch: {path}"
                )

            if name in registry:
                raise ValueError(
                    f"Duplicate skill: {name}"
                )

            registry[name] = {
                "name": name,
                "description": description,
                "path": str(
                    path.relative_to(self.project_root)
                )
            }

        self.registry = registry

        return registry

    # ==========================
    # LEVEL 3: SKILL ACTIVATION
    # ==========================

    def activate_skill(self, skill_name: str) -> str:

        if not self.registry:
            self.discover_skills()

        if skill_name not in self.registry:
            raise ValueError(
                f"Unknown skill: {skill_name}"
            )

        if skill_name not in self.loaded_skills:

            path = (
                self.project_root
                / self.registry[skill_name]["path"]
            )

            self.loaded_skills[skill_name] = (
                path.read_text(encoding="utf-8-sig")
            )

        return self.loaded_skills[skill_name]

    # ==========================
    # CONTEXT TRACE
    # ==========================

    def get_loaded_skills(self) -> list[str]:

        return list(self.loaded_skills.keys())


# ==========================
# DEMONSTRATION
# ==========================

if __name__ == "__main__":

    from pprint import pprint

    loader = SkillContextLoader()

    global_context = loader.load_global_context()

    print("\n===== GLOBAL CONTEXT =====")
    print("AGENTS.md loaded")
    print("Characters:", len(global_context))

    print("\n===== SKILL DISCOVERY =====")
    pprint(loader.discover_skills())

    print("\nLoaded skills:")
    pprint(loader.get_loaded_skills())

    print("\n===== ACTIVATE DARJA SKILL =====")

    darja_context = loader.activate_skill(
        "darja-proposal-clusterer"
    )

    print("Characters:", len(darja_context))
    pprint(loader.get_loaded_skills())

    print("\n===== ACTIVATE FUNDING SKILL =====")

    funding_context = loader.activate_skill(
        "quadratic-funding"
    )

    print("Characters:", len(funding_context))
    pprint(loader.get_loaded_skills())

# Baladiya-Trust - Technical responsibilities: Melek Ferjani
