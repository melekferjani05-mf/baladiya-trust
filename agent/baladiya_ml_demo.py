
import asyncio
from pprint import pprint

from agent.baladiya_agent import build_baladiya_agent


async def main():

    agent = build_baladiya_agent()

    initial_state = {
        "thread_id": "baladiya-ml-demo-001",
        "municipality": "Tunis",
        "darja_input": "Dhaw fel kayes ma yekhdemch",
        "quantity": 10,
        "project_id": "TUN-ECL-001",
        "contributions": [1000, 1000, 1000],
        "location": "Tunis",
        "existing_proposals": [],
        "correction_attempts": 0,
        "telemetry": {
            "chantier_code": "TUN-ECL-001",
            "latitude": 36.80,
            "longitude": 10.18,
            "avancement_pct": 20,
            "budget_verse_pct": 60,
            "depense_jour_tnd": 3000
        }
    }

    config = {
        "configurable": {
            "thread_id": "baladiya-ml-demo-001"
        }
    }

    result = await asyncio.wait_for(
        agent.ainvoke(initial_state, config=config),
        timeout=120
    )

    print("\n===== ML ANOMALY REPORT =====")
    pprint(result.get("anomaly_report"))

    print("\n===== EXECUTION TRACE =====")
    pprint(result.get("skills_trace"))

    print("\n===== FINAL STATUS =====")
    print(result.get("status"))

    print("\n===== FINAL EXPLANATION =====")
    print(result.get("final_explanation"))


if __name__ == "__main__":
    asyncio.run(main())

# Baladiya-Trust - Technical responsibilities: Houmli Rawen, Melek Ferjani
