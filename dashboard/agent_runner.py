import os
import sys
import uuid
import subprocess

from pathlib import Path

from dashboard.api_client import (
    API_URL,
    fetch_municipalities,
)


ROOT = Path(__file__).resolve().parents[1]


def run_workflow(action, thread_id, proposal_id=None):

    if action not in ("start", "resume", "recover"):
        raise ValueError("Invalid workflow action.")

    env = os.environ.copy()
    env["PYTHONIOENCODING"] = "utf-8"
    env["PYTHONUTF8"] = "1"

    required = [
        "DJANGO_AGENT_USERNAME",
        "DJANGO_AGENT_PASSWORD",
        "BALADIYA_POSTGRES_PASSWORD",
    ]

    missing = [
        name for name in required
        if not env.get(name)
    ]

    if missing:
        raise RuntimeError(
            "Missing configuration: " + ", ".join(missing)
        )

    env["DJANGO_API_URL"] = API_URL
    env["BALADIYA_DATA_MODE"] = "DJANGO"
    env["BALADIYA_ENABLE_SETTLEMENT"] = "0"

    command = [
        sys.executable,
        "-m",
        "agent.baladiya_django_persistent_demo",
        action,
        thread_id
    ]

    if action == "start":
        command.extend([
            "--proposal-id",
            str(int(proposal_id))
        ])

    try:
        process = subprocess.run(
            command,
            cwd=str(ROOT),
            env=env,
            stdin=subprocess.DEVNULL,
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            timeout=180
        )

    except subprocess.TimeoutExpired:
        raise RuntimeError(
            f"Workflow timeout. Check thread {thread_id} before retrying."
        ) from None

    return {
        "thread_id": thread_id,
        "success": process.returncode == 0,
        "status": next(
            (
                line.split(":", 1)[1].strip()
                for line in reversed(process.stdout.splitlines())
                if line.startswith("Status:")
            ),
            None
        ),
        "approval_pending": (
            "===== WORKFLOW PAUSED ====="
            in process.stdout
        )
    }


def start_proposal_workflow(token, proposal_id):

    municipalities = fetch_municipalities(token)

    allowed = {
        str(p["id"])
        for m in municipalities
        for p in m["proposals"]
        if p["status"] in ("SUBMITTED", "UNDER_REVIEW")
    }

    if str(proposal_id) not in allowed:
        raise PermissionError(
            "Proposal unavailable or already processed."
        )

    thread_id = "dashboard-" + uuid.uuid4().hex

    result = run_workflow(
        "start",
        thread_id,
        proposal_id
    )

    if not (
        result["success"]
        and result["approval_pending"]
    ):
        result = run_workflow(
            "recover",
            thread_id
        )

    municipalities = fetch_municipalities(token)

    result["approval_pending"] = any(
        e["threadId"] == thread_id
        and e["humanDecision"] == "PENDING"
        for m in municipalities
        for p in m["proposals"]
        for e in p["agentExecutions"]
    )

    return result


def decide_workflow(token, result_id, decision):

    from dashboard.api_client import authenticated_client

    if decision not in ("APPROVED", "REJECTED"):
        raise ValueError("Invalid human decision.")

    municipalities = fetch_municipalities(token)

    matches = [
        e
        for m in municipalities
        for p in m["proposals"]
        for e in p["agentExecutions"]
        if str(e["id"]) == str(result_id)
        and e["humanDecision"] == "PENDING"
        and e["threadId"].startswith("dashboard-")
    ]

    if len(matches) != 1:
        raise PermissionError(
            "Pending workflow unavailable."
        )

    client = authenticated_client(token)

    saved = client._request(
        "POST",
        f"/api/v1/agent-results/{int(result_id)}/decide/",
        {"human_decision": decision}
    )

    if (
        saved.get("human_decision") != decision
        or not saved.get("decided_by")
        or not saved.get("decided_at")
        or saved.get("thread_id") != matches[0]["threadId"]
    ):
        raise RuntimeError(
            "Authenticated decision not confirmed."
        )

    return saved


def resume_workflow(token, thread_id):

    municipalities = fetch_municipalities(token)

    matches = [
        e
        for m in municipalities
        for p in m["proposals"]
        for e in p["agentExecutions"]
        if e["threadId"] == thread_id
        and e["threadId"].startswith("dashboard-")
        and e["humanDecision"] in ("APPROVED", "REJECTED")
    ]

    if len(matches) != 1:
        raise PermissionError(
            "Authenticated human decision required."
        )

    expected_status = (
        "HUMAN_APPROVED"
        if matches[0]["humanDecision"] == "APPROVED"
        else "HUMAN_REJECTED"
    )

    result = run_workflow("resume", thread_id)

    if (
        not result["success"]
        or result["status"] != expected_status
    ):
        raise RuntimeError(
            "Workflow completion not confirmed. "
            "Check the existing checkpoint before retrying."
        )

    return result

# Baladiya-Trust - Technical responsibilities: Melek Ferjani, Mohamed Khalil Jbali
