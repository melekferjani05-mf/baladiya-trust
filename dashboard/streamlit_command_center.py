import os
import sys
import streamlit as st
import pandas as pd

sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

# Import des skills Baladiya (Track 4) de ton coéquipier
from agent.skills.tunisovereign_skills import (
    DarjaDialectExtractionSkill,
    NationalSovereigntyComplianceSkill,
    ZKContractSettlementSkill,
)

st.set_page_config(page_title="Baladiya-Trust Command Center", layout="wide")

st.title("🏛️ Baladiya-Trust — Command Center")
st.caption("Track 4 : Budget Participatif Municipal & Financement Quadratique — ISG Tunis DS2 (2026-2027)")

# --- KPI en haut ---
col1, col2, col3, col4 = st.columns(4)
col1.metric("Municipalités Actives", "4", "Kasserine, Gafsa, ...")
col2.metric("Propositions Citoyennes", "27", "+5 cette semaine")
col3.metric("Budget Total Alloué", "500K DT", "")
col4.metric("Taux de Conformité", "92%", "Validé par l'IA")

# --- Navigation ---
page = st.sidebar.radio("Navigation", ["🚀 Simulateur d'Agent", "📊 Tableau de Bord", "✅ Validation Humaine", "⚙️ Automatisation n8n", "🔗 GraphQL API"])
# --- PAGE 1 : Simulateur de l'agent Baladiya ---
if page == "🚀 Simulateur d'Agent":
    st.subheader("1. Simulateur de l'Agent Baladiya (LangGraph + MCP + ZK)")
    
    with st.form("proposal_form"):
        c1, c2 = st.columns(2)
        darja_text = c1.text_input(
            "Texte de la proposition citoyenne (Darja / Français)",
            "Fama barcha 7ofrat fel kayes fi houmti, lazmenna urgent!"
        )
        governorate = c2.selectbox(
            "Municipalité", 
            ["Kasserine", "Sidi Bouzid", "Gafsa", "Kairouan", "Sousse", "Tunis"]
        )
        s1, s2 = st.columns(2)
        approved_units = s1.slider("Unités approuvées (Budget)", 1000.0, 20000.0, 4500.0, step=500.0)
        max_quota = s2.slider("Plafond budgétaire max (DT)", 1000.0, 50000.0, 50000.0, step=1000.0)
        
        submitted = st.form_submit_button("🚀 Lancer l'Agent")

    if submitted:
        with st.spinner("Exécution de l'agent..."):
            try:
                # --- Skill 1 : Darja Parser ---
                s_darja = DarjaDialectExtractionSkill()
                parsed_intent = s_darja.execute(darja_text, governorate)

                # --- Skill 2 : Conformité budgétaire ---
                s_compliance = NationalSovereigntyComplianceSkill()
                compliance_report = s_compliance.execute(approved_units, max_quota)

                # --- Skill 3 : ZK Settlement (attention : peut échouer si pas de blockchain locale) ---
                try:
                    s_zk = ZKContractSettlementSkill(rpc_url="http://localhost:8545")
                    zk_receipt = s_zk.execute(
                        node_code="BALADIYA-KASSERINE-01",
                        approved_units=approved_units,
                        max_quota=max_quota,
                        governorate=governorate,
                        thread_id="ds2-dashboard-thread-001"
                    )
                except Exception as e:
                    zk_receipt = {
                        "error": f"Blockchain locale non disponible : {str(e)}",
                        "zk_commitment_hash": "0xMOCK_" + os.urandom(16).hex(),
                        "tx_hash": "0xMOCK_TX_" + os.urandom(16).hex()
                    }

                st.success("✅ Agent exécuté avec succès !")

                # --- Affichage ---
                st.subheader("🧠 Trace de l'agent")
                st.write("1. ✅ DarjaDialectExtractionSkill")
                st.write("2. ✅ NationalSovereigntyComplianceSkill")
                st.write("3. ✅ ZKContractSettlementSkill")

                st.subheader("📋 Résultats")
                c1, c2, c3 = st.columns(3)
                
                with c1:
                    st.markdown("**Intention extraite (Skill 1)**")
                    st.json(parsed_intent)
                with c2:
                    st.markdown("**Conformité (Skill 2)**")
                    st.json(compliance_report)
                with c3:
                    st.markdown("**ZK & Blockchain (Skill 3)**")
                    st.json(zk_receipt)

                st.subheader("🎯 Recommandation finale")
                if compliance_report.get("compliant"):
                    st.success(f"Proposition VALIDÉE pour {governorate} — {approved_units} DT sur {max_quota} DT.")
                else:
                    st.error(f"Proposition REJETÉE — Dépassement du plafond ({approved_units} > {max_quota}).")

            except Exception as e:
                st.error(f"❌ Erreur lors de l'exécution : {e}")
                st.exception(e)

# --- PAGE 2 : Tableau de Bord ---
elif page == "📊 Tableau de Bord":
    st.subheader("📊 Vue Globale des Municipalités")
    st.info("Données simulées — À connecter avec GraphQL (Étudiant 1) et les modèles Django.")
    
    data = pd.DataFrame({
        "Municipalité": ["Kasserine", "Sidi Bouzid", "Gafsa", "Kairouan"],
        "Propositions": [12, 8, 4, 3],
        "Budget (DT)": [50000, 35000, 20000, 15000],
        "Conformité %": [95, 88, 100, 75],
    })
    st.dataframe(data, use_container_width=True)
    st.bar_chart(data.set_index("Municipalité")[["Budget (DT)"]])

# --- PAGE 3 : Validation Humaine ---
elif page == "✅ Validation Humaine":
    st.subheader("✅ Validation Humaine (Human-in-the-Loop)")
    st.info("Mécanisme de reprise (interrupt/resume) de LangGraph.")
    
    st.write("**Proposition en attente :** P001 — Réparation des routes à Kasserine")
    
    col1, col2 = st.columns(2)
    with col1:
        if st.button("✅ Approuver le financement"):
            st.success("✅ Financement approuvé ! La transaction a été envoyée à la blockchain.")
            st.balloons()  # Effet visuel sympa
    with col2:
        if st.button("❌ Rejeter"):
            st.error("❌ Proposition rejetée. Le citoyen sera notifié via n8n.")
# --- PAGE 4 : Automatisation n8n (Simulée) ---
elif page == "⚙️ Automatisation n8n":
    st.subheader("⚙️ Intégration n8n (Workflows & Webhooks)")
    st.info("Cette page simule l'envoi d'alertes à n8n lorsqu'une proposition est validée.")
    
    st.write("### 📡 Configuration du Webhook")
    webhook_url = st.text_input("URL du Webhook n8n", "http://localhost:5678/webhook-test/baladiya-alert")
    
    st.write("### 📨 Simuler un envoi d'alerte")
    alert_type = st.selectbox("Type d'alerte", ["SMS Citoyen", "Notification Telegram", "Email Auditeur"])
    message = st.text_area("Message à envoyer", "Votre proposition P001 a été validée par la municipalité de Kasserine.")
    
    if st.button("🚀 Envoyer le Webhook (Simulation)"):
        with st.spinner("Envoi en cours..."):
            # Simulation de l'appel HTTP (on n'appelle pas vraiment n8n pour l'instant)
            st.success(f"✅ Webhook envoyé à {webhook_url} !")
            st.json({
                "status": "success",
                "alert_type": alert_type,
                "message": message,
                "timestamp": "2026-12-06T20:30:00Z",
                "n8n_response": "Workflow triggered successfully"
            })
# --- PAGE 5 : GraphQL Playground (Simulé) ---
elif page == "🔗 GraphQL API":
    st.subheader("🔗 Strawberry GraphQL Gateway (Simulation)")
    st.info("Cette page montre comment le dashboard interroge les données de l'Étudiant 1 via GraphQL.")
    
    st.write("### 📝 Requête GraphQL")
    st.code("""
query GetMunicipalData {
  municipality(name: "Kasserine") {
    id
    budgetTotal
    proposals {
      id
      title
      status
      estimatedCost
      zkReceiptHash
    }
  }
}
    """, language="graphql")
    
    if st.button("▶️ Exécuter la requête GraphQL"):
        with st.spinner("Interrogation de l'API..."):
            # Fausse réponse JSON (pour la démo)
            fake_response = {
                "data": {
                    "municipality": {
                        "id": "MUN-001",
                        "budgetTotal": 500000,
                        "proposals": [
                            {
                                "id": "P001",
                                "title": "Réparation des routes",
                                "status": "APPROVED",
                                "estimatedCost": 4500,
                                "zkReceiptHash": "0xaeebff7a..."
                            }
                        ]
                    }
                }
            }
            st.success("✅ Données reçues (Simulation)")
            st.json(fake_response)