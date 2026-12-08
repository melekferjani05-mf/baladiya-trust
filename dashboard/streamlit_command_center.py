import os
import sys
import streamlit as st
import pandas as pd
import numpy as np
import requests
import json

sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from dashboard.api_client import (
    login_dashboard,
    fetch_municipalities,
    execute_graphql,
    MUNICIPALITIES_QUERY,
)

st.set_page_config(page_title="Baladiya-Trust Command Center", layout="wide")

# ==========================================
# OPTION 1 : DESIGN PERSONNALISÉ (CSS)
# ==========================================
st.markdown("""
    <style>
    /* Couleur de fond principale */
    .stApp {
        background-color: #0E1117;
    }
    /* Style de la bannière */
    .banner {
        background: linear-gradient(90deg, #d32f2f 0%, #b71c1c 100%);
        padding: 20px;
        border-radius: 10px;
        color: white;
        text-align: center;
        margin-bottom: 20px;
        box-shadow: 0 4px 6px rgba(0,0,0,0.3);
    }
    .banner h1 {
        margin: 0;
        font-size: 2.5em;
        font-weight: bold;
    }
    .banner p {
        margin: 5px 0 0 0;
        font-size: 1.1em;
        opacity: 0.9;
    }
    /* Style des cartes KPI */
    div[data-testid="stMetricValue"] {
        color: #ffffff;
        font-size: 2rem;
    }
    </style>
""", unsafe_allow_html=True)

# Bannière personnalisée
st.markdown("""
    <div class="banner">
        <h1>🇹🇳 Baladiya-Trust</h1>
        <p>Command Center — Budget Participatif & Financement Quadratique (ISG Tunis)</p>
    </div>
""", unsafe_allow_html=True)



# ==========================================
# AUTHENTIFICATION JWT
# ==========================================

if not st.session_state.get("access_token"):

    st.subheader("Connexion au Command Center")

    with st.form("login_form", clear_on_submit=True):
        username = st.text_input("Nom d'utilisateur")
        password = st.text_input(
            "Mot de passe",
            type="password"
        )
        submitted = st.form_submit_button("Se connecter")

    if submitted:
        try:
            st.session_state["access_token"] = login_dashboard(
                username, password
            )
            st.rerun()

        except Exception:
            st.error("Connexion impossible. Verifiez vos identifiants.")

    st.stop()

token = st.session_state["access_token"]

if st.sidebar.button("Se deconnecter"):
    st.session_state.pop("access_token", None)
    st.session_state.pop("telemetry_cursor", None)
    st.session_state.pop("telemetry_live_events", None)
    st.rerun()

try:
    municipalities = fetch_municipalities(token)

except Exception as exc:
    st.error("Impossible de recuperer les donnees GraphQL.")
    st.caption(str(exc))
    st.stop()


# ==========================================
# INDICATEURS REELS
# ==========================================

proposals = [
    proposal
    for municipality in municipalities
    for proposal in municipality["proposals"]
]

executions = [
    execution
    for proposal in proposals
    for execution in proposal["agentExecutions"]
]

years = sorted({
    budget["fiscalYear"]
    for municipality in municipalities
    for budget in municipality["budgets"]
}, reverse=True)

year = st.sidebar.selectbox("Exercice budgetaire", years) if years else None

budgets = [
    budget
    for municipality in municipalities
    for budget in municipality["budgets"]
    if budget["fiscalYear"] == year
]

total_budget = sum(b["totalEnvelope"] for b in budgets)

compliant = sum(
    e["policyCompliant"] is True
    for e in executions
)

compliance_rate = (
    100 * compliant / len(executions)
    if executions else None
)

c1, c2, c3, c4 = st.columns(4)

c1.metric("Municipalites", len(municipalities))
c2.metric("Propositions citoyennes", len(proposals))
c3.metric("Budget total", f"{total_budget:,.0f} TND")
c4.metric(
    "Conformite des executions",
    f"{compliance_rate:.1f}%" if compliance_rate is not None else "N/A"
)

st.caption("Source : Django ORM via Strawberry GraphQL")
st.divider()


# ==========================================
# NAVIGATION
# ==========================================

page = st.sidebar.radio("Navigation", [
    "Tableau de bord",
    "Simulateur d'agent",
    "Carte des projets",
    "Validation humaine",
    "Automatisation n8n",
    "GraphQL API"
])



# ==========================================
# LIVE SSE MONITORING
# ==========================================

@st.fragment(run_every=3)
def live_telemetry_panel():

    from dashboard.sse_client import receive_telemetry_events

    try:

        result = receive_telemetry_events(
            token,
            st.session_state.get("telemetry_cursor")
        )

        st.session_state["telemetry_cursor"] = result["last_id"]

        if result["events"]:

            history = st.session_state.get(
                "telemetry_live_events", []
            )

            st.session_state["telemetry_live_events"] = (
                history + result["events"]
            )[-10:]

            st.rerun()

        st.success("SSE connecte - Surveillance en temps reel")

        history = st.session_state.get(
            "telemetry_live_events", []
        )

        if history:

            latest = history[-1]

            message = (
                f'{latest["chantier_code"]} | '
                f'{latest["anomaly_type"]} | '
                f'{latest["severity"]}'
            )

            if latest["is_anomaly"]:
                st.error("ALERTE : " + message)
            else:
                st.success("Nouvelle inspection : " + message)

            with st.expander("Derniers evenements SSE"):
                st.dataframe(
                    pd.DataFrame(history)[[
                        "reading_id",
                        "chantier_code",
                        "governorate",
                        "anomaly_type",
                        "severity",
                        "received_at"
                    ]],
                    hide_index=True
                )

        else:
            st.caption("En attente de nouvelles inspections.")

    except Exception:
        st.warning(
            "Flux SSE indisponible. "
            "Verifiez la connexion ou reconnectez-vous."
        )


if page in ("Tableau de bord", "Carte des projets"):

    if st.sidebar.checkbox("Surveillance SSE en direct", value=True):
        live_telemetry_panel()


if page == "Tableau de bord":

    st.subheader("Vue globale des municipalites")

    rows = []

    for municipality in municipalities:

        selected = [
            b for b in municipality["budgets"]
            if b["fiscalYear"] == year
        ]

        rows.append({
            "Municipalite": municipality["name"],
            "Gouvernorat": municipality["governorate"],
            "Propositions": len(municipality["proposals"]),
            "Budget total TND": sum(
                b["totalEnvelope"] for b in selected
            ),
            "Budget engage TND": sum(
                b["committedAmount"] for b in selected
            ),
            "Budget disponible TND": sum(
                b["availableAmount"] for b in selected
            )
        })

    if rows:
        df = pd.DataFrame(rows)

        st.dataframe(df, use_container_width=True)

        st.bar_chart(
            df.set_index("Municipalite")[
                ["Budget engage TND", "Budget disponible TND"]
            ]
        )
    else:
        st.info("Aucune municipalite accessible.")

    st.subheader("Propositions citoyennes")

    if proposals:
        st.dataframe(pd.DataFrame([
            {
                "ID": p["id"],
                "Titre": p["title"],
                "Categorie": p["category"],
                "Statut": p["status"],
                "Contributions TND": p["totalContributions"],
                "Votes": p["votesCount"]
            }
            for p in proposals
        ]), use_container_width=True)

    st.subheader("Transactions blockchain verifiees")

    receipts = [
        {
            "Thread ID": e["threadId"],
            "Transaction": e["zkReceipt"]["txHash"],
            "Bloc": e["zkReceipt"]["blockNumber"],
            "Montant municipal TND": e["municipalMatching"],
            "Mode": e["zkReceipt"]["mode"],
            "Fonds reels transferes": e["zkReceipt"]["fundsReleased"]
        }
        for e in executions
        if e.get("zkReceipt")
        and e["zkReceipt"]["verified"] is True
    ]

    if receipts:
        st.dataframe(
            pd.DataFrame(receipts),
            use_container_width=True
        )
        st.caption("Blockchain locale de test Anvil.")
    else:
        st.info("Aucun recu blockchain verifie.")



elif page == "Simulateur d'agent":

    from dashboard.agent_runner import start_proposal_workflow

    st.subheader("Simulateur de l'agent Baladiya-Trust")

    st.info(
        "LangGraph + FastMCP + Quadratic Funding "
        "+ PostgreSQL Checkpoint"
    )

    eligible = {
        p["id"]: p
        for p in proposals
        if p["status"] in ("SUBMITTED", "UNDER_REVIEW")
        and not any(
            e["humanDecision"] == "PENDING"
            for e in p["agentExecutions"]
        )
    }

    if not eligible:

        st.warning(
            "Aucune nouvelle proposition disponible "
            "pour le moment."
        )

    else:

        selected = st.selectbox(
            "Selectionner une proposition citoyenne",
            list(eligible.keys()),
            format_func=lambda x: eligible[x]["title"]
        )

        proposal = eligible[selected]

        st.write("Description :", proposal["description"])
        st.write("Categorie :", proposal["category"])
        st.write("Localisation :", proposal["location"])

        st.metric(
            "Contributions citoyennes",
            f'{proposal["totalContributions"]:,.0f} TND'
        )

        if st.button("Lancer l'agent LangGraph"):

            try:

                with st.spinner("Execution du workflow LangGraph..."):

                    result = start_proposal_workflow(
                        token,
                        selected
                    )

                st.write("Thread ID :", result["thread_id"])

                if result["success"] and result["approval_pending"]:

                    st.success(
                        "Workflow suspendu en attente "
                        "de validation humaine."
                    )

                    st.info(
                        "Checkpoint sauvegarde dans PostgreSQL."
                    )

                else:

                    st.warning(
                        "Workflow non confirme en attente "
                        "de validation. Verifiez le thread "
                        "avant toute nouvelle tentative."
                    )

            except Exception as exc:

                st.error(str(exc))



elif page == "Validation humaine":

    from dashboard.agent_runner import (
        decide_workflow,
        resume_workflow
    )

    st.subheader("Validation humaine - Human-in-the-Loop")

    st.info(
        "Les decisions sont enregistrees dans Django "
        "avec le compte authentifie de l'auditeur."
    )

    pending = {
        str(e["id"]): (p, e)
        for p in proposals
        for e in p["agentExecutions"]
        if e["humanDecision"] == "PENDING"
        and e["threadId"].startswith("dashboard-")
    }

    if not pending:

        st.info("Aucune proposition en attente de validation.")

    else:

        selected = st.selectbox(
            "Proposition en attente",
            list(pending.keys()),
            format_func=lambda x: pending[x][0]["title"]
        )

        proposal, execution = pending[selected]

        st.write("Thread ID :", execution["threadId"])
        st.write("Description :", proposal["description"])
        st.write("Statut :", execution["humanDecision"])
        st.write("Controle des anomalies :", execution["anomalyStatus"])

        c1, c2, c3 = st.columns(3)

        c1.metric(
            "Contributions",
            f'{proposal["totalContributions"]:,.0f} TND'
        )

        c2.metric(
            "Financement municipal",
            f'{execution["municipalMatching"]:,.0f} TND'
        )

        c3.metric(
            "Financement total",
            f'{execution["totalFunding"]:,.0f} TND'
        )

        if execution["policyCompliant"]:
            st.success("Policy Gate : conforme")
        else:
            st.error("Policy Gate : non conforme")

        c1, c2 = st.columns(2)

        decision = None

        if c1.button(
            "Approuver le financement",
            disabled=not execution["policyCompliant"]
        ):
            decision = "APPROVED"

        if c2.button("Rejeter le financement"):
            decision = "REJECTED"

        if decision:

            try:

                saved = decide_workflow(
                    token,
                    selected,
                    decision
                )

                st.success(
                    "Decision authentifiee enregistree dans Django."
                )

                st.json({
                    "result_id": saved["id"],
                    "human_decision": saved["human_decision"],
                    "decided_by": saved["decided_by"],
                    "decided_at": saved["decided_at"]
                })

                try:
                    with st.spinner(
                        "Restauration du checkpoint PostgreSQL..."
                    ):
                        final = resume_workflow(
                            token,
                            saved["thread_id"]
                        )

                    st.success(
                        "Workflow LangGraph termine avec succes."
                    )

                    st.json({
                        "thread_id": final["thread_id"],
                        "status": final["status"],
                        "funds_released": False
                    })

                    st.caption(
                        "Mode demonstration : aucun transfert "
                        "de fonds reels."
                    )

                except Exception as exc:
                    st.warning(
                        "Decision enregistree dans Django, "
                        "mais reprise LangGraph non confirmee."
                    )
                    st.write("Thread ID :", saved["thread_id"])
                    st.error(str(exc))

            except Exception as exc:
                st.error(str(exc))



elif page == "Carte des projets":

    st.subheader("Carte des inspections de chantiers")

    st.info(
        "Donnees GPS simulees, transmises par gRPC "
        "et analysees par Machine Learning."
    )

    query = """
    query {
      telemetryInspections {
        chantierCode
        governorate
        latitude
        longitude
        isAnomaly
        anomalyType
        severity
        dataSource
        receivedAt
      }
    }
    """

    try:

        data = execute_graphql(token, query)

        inspections = data["telemetryInspections"]

        if not inspections:

            st.info("Aucune inspection disponible.")

        else:

            df = pd.DataFrame(inspections)

            anomalies = int(df["isAnomaly"].sum())

            c1, c2, c3 = st.columns(3)

            c1.metric("Chantiers suivis", len(df))
            c2.metric("Inspections normales", len(df) - anomalies)
            c3.metric("Anomalies detectees", anomalies)

            df["color"] = df["isAnomaly"].map({
                True: "#EF4444",
                False: "#22C55E"
            })

            st.map(
                df,
                latitude="latitude",
                longitude="longitude",
                color="color",
                size=250
            )

            st.markdown(
                "?? Inspection normale | ?? Anomalie detectee"
            )

            st.subheader("Derniere inspection par chantier")

            st.dataframe(
                df[[
                    "chantierCode",
                    "governorate",
                    "anomalyType",
                    "severity",
                    "receivedAt"
                ]],
                use_container_width=True,
                hide_index=True
            )

            st.caption(
                "Source : Simulateur - gRPC - ML - Django - GraphQL. "
                "Positions GPS simulees."
            )

    except Exception as exc:

        st.error("Impossible de charger les inspections.")
        st.caption(str(exc))



elif page == "Automatisation n8n":

    from datetime import datetime, timezone

    st.subheader("Automatisation n8n - Baladiya-Trust")

    mode = st.radio(
        "Mode du webhook",
        ["Test", "Production"]
    )

    webhook_url = (
        os.getenv("BALADIYA_N8N_TEST_WEBHOOK_URL", "http://127.0.0.1:5678/webhook-test/baladiya-alert")
        if mode == "Test"
        else os.getenv("BALADIYA_N8N_WEBHOOK_URL", "http://127.0.0.1:5678/webhook/baladiya-alert")
    )

    st.code(webhook_url)

    query = """
    {
      telemetryInspections {
        chantierCode
        governorate
        isAnomaly
        anomalyType
        severity
      }
    }
    """

    try:

        data = execute_graphql(token, query)

        anomalies = {
            item["chantierCode"]: item
            for item in data["telemetryInspections"]
            if item["isAnomaly"]
            and item["severity"] == "CRITICAL"
        }

        if not anomalies:

            st.info("Aucune anomalie critique disponible.")

        else:

            selected = st.selectbox(
                "Selectionner une anomalie critique",
                list(anomalies.keys())
            )

            anomaly = anomalies[selected]

            payload = {
                "event_type": "CRITICAL_ANOMALY",
                "chantier_code": selected,
                "governorate": anomaly["governorate"],
                "anomaly_type": anomaly["anomalyType"],
                "severity": anomaly["severity"],
                "alert_type": "Notification Auditeur",
                "message": (
                    f'Alerte critique sur {selected}: '
                    f'{anomaly["anomalyType"]}'
                ),
                "timestamp": datetime.now(timezone.utc).isoformat(),
                "source": "Baladiya-Trust"
            }

            st.subheader("Evenement a transmettre")
            st.json(payload)

            if st.button("Envoyer le webhook n8n"):

                import os

                secret = os.getenv("BALADIYA_N8N_SECRET")

                if not secret:
                    raise RuntimeError(
                        "Missing BALADIYA_N8N_SECRET configuration."
                    )

                response = requests.post(
                    webhook_url,
                    json=payload,
                    headers={
                        "X-Baladiya-Secret": secret
                    },
                    timeout=10,
                    allow_redirects=False
                )

                st.write("HTTP Status:", response.status_code)

                if 200 <= response.status_code < 300:
                    st.success("Webhook accepte par n8n.")
                    st.write(response.text)
                else:
                    st.error(response.text)

    except Exception as exc:
        st.error(str(exc))


elif page == "GraphQL API":

    st.subheader("Strawberry GraphQL Gateway")

    st.code(MUNICIPALITIES_QUERY, language="graphql")

    if st.button("Executer la requete GraphQL"):
        try:
            data = execute_graphql(
                token, MUNICIPALITIES_QUERY
            )
            st.success("Reponse recue depuis Django.")
            st.json(data)
        except Exception as exc:
            st.error(str(exc))


else:
    st.info("Module en cours de connexion au backend.")

# Baladiya-Trust - Technical responsibilities: Mohamed Khalil Jbali
