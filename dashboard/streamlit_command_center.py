import os
import sys
import streamlit as st
import pandas as pd
import numpy as np
import requests
import json

sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

# Import des skills Baladiya (Track 4)
from agent.skills.tunisovereign_skills import (
    DarjaDialectExtractionSkill,
    NationalSovereigntyComplianceSkill,
    ZKContractSettlementSkill,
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


# --- KPIs en haut ---
col1, col2, col3, col4 = st.columns(4)
col1.metric("Municipalités Actives", "4", "Kasserine, Gafsa...")
col2.metric("Propositions Citoyennes", "27", "+5 cette semaine")
col3.metric("Budget Total Alloué", "500K DT", "")
col4.metric("Taux de Conformité", "92%", "Validé par l'IA")

st.divider()

# --- Navigation ---
page = st.sidebar.radio("📌 Navigation", [
    "🚀 Simulateur d'Agent", 
    "📊 Tableau de Bord", 
    "🗺️ Carte des Projets",
    "✅ Validation Humaine", 
    "⚙️ Automatisation n8n", 
    "🔗 GraphQL API"
])

# --- PAGE 1 : Simulateur de l'agent Baladiya ---
if page == "🚀 Simulateur d'Agent":
    st.subheader("1. Simulateur de l'Agent Baladiya (LangGraph + MCP + ZK)")
    st.info("Testez une proposition citoyenne en Darja et observez l'IA et la blockchain réagir.")
    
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
                # Skill 1
                s_darja = DarjaDialectExtractionSkill()
                parsed_intent = s_darja.execute(darja_text, governorate)
                # Skill 2
                s_compliance = NationalSovereigntyComplianceSkill()
                compliance_report = s_compliance.execute(approved_units, max_quota)
                # Skill 3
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

# --- PAGE 2 : Tableau de Bord ---
elif page == "📊 Tableau de Bord":
    st.subheader("📊 Vue Globale des Municipalités")
    st.info("Données simulées — À connecter avec GraphQL (Étudiant 1).")
    
    data = pd.DataFrame({
        "Municipalité": ["Kasserine", "Sidi Bouzid", "Gafsa", "Kairouan"],
        "Propositions": [12, 8, 4, 3],
        "Budget (DT)": [50000, 35000, 20000, 15000],
        "Conformité %": [95, 88, 100, 75],
    })
    st.dataframe(data, use_container_width=True)
    st.bar_chart(data.set_index("Municipalité")[["Budget (DT)"]])

# ==========================================
# OPTION 2 : CARTE GÉOGRAPHIQUE
# ==========================================
elif page == "🗺️ Carte des Projets":
    st.subheader("🗺️ Carte des Propositions Citoyennes")
    st.info("Visualisation géographique des projets validés en Tunisie.")
    
    # Coordonnées GPS (Latitude, Longitude)
    df_map = pd.DataFrame({
        "lat": [35.1676, 35.0000, 34.4250, 35.6781, 35.8256, 36.8065],
        "lon": [8.8365, 9.4833, 8.7842, 10.1000, 10.6084, 10.1815],
        "Municipalité": ["Kasserine", "Sidi Bouzid", "Gafsa", "Kairouan", "Sousse", "Tunis"],
        "Projets": [12, 8, 4, 3, 15, 25]
    })
    
    # Affichage de la carte (plus la valeur "Projets" est grande, plus le point est gros)
    st.map(df_map, latitude="lat", longitude="lon", size="Projets", color="#d32f2f")
    
    st.write("### Détails par Municipalité")
    st.table(df_map.set_index("Municipalité")[["Projets"]])

# --- PAGE 3 : Validation Humaine ---
elif page == "✅ Validation Humaine":
    st.subheader("✅ Validation Humaine (Human-in-the-Loop)")
    st.warning("Mécanisme de reprise (interrupt/resume) de LangGraph.")
    
    st.write("**Proposition en attente :** P001 — Réparation des routes à Kasserine")
    
    col1, col2 = st.columns(2)
    with col1:
        if st.button("✅ Approuver le financement"):
            st.success("✅ Financement approuvé ! La transaction a été envoyée à la blockchain.")
            st.balloons()
    with col2:
        if st.button("❌ Rejeter"):
            st.error("❌ Proposition rejetée. Le citoyen sera notifié via n8n.")

# --- PAGE 4 : Automatisation n8n ---
elif page == "⚙️ Automatisation n8n":
    st.subheader("⚙️ Intégration n8n (Workflows & Webhooks)")
    st.info("Cette page envoie un vrai webhook HTTP à n8n lorsqu'une proposition est validée.")
    
    st.write("### 📡 Configuration du Webhook")
    # On met l'URL par défaut de n8n en mode test
    webhook_url = st.text_input("URL du Webhook n8n", "http://localhost:5678/webhook-test/baladiya-alert")
    
    st.write("### 📨 Simuler un envoi d'alerte")
    alert_type = st.selectbox("Type d'alerte", ["SMS Citoyen", "Notification Telegram", "Email Auditeur"])
    message = st.text_area("Message à envoyer", "Votre proposition P001 a été validée par la municipalité de Kasserine.")
    
    if st.button("🚀 Envoyer le Webhook (Réel)"):
        with st.spinner("Envoi en cours vers n8n..."):
            # Préparation des données à envoyer (payload)
            payload = {
                "alert_type": alert_type,
                "message": message,
                "timestamp": "2026-12-06T20:30:00Z",
                "source": "Baladiya-Trust Dashboard"
            }
            
            try:
                # Le VRAI appel HTTP vers n8n
                response = requests.post(webhook_url, json=payload, timeout=5)
                
                # Vérifier si n8n a bien reçu le message (Code HTTP 200)
                if response.status_code == 200:
                    st.success("✅ Webhook envoyé avec succès à n8n !")
                    st.json({
                        "status": "success",
                        "n8n_response": response.text if response.text else "Reçu (Workflow déclenché)",
                        "payload_envoyé": payload
                    })
                else:
                    st.warning(f"⚠️ n8n a répondu avec le code {response.status_code}")
                    st.text(response.text)
                    
            except requests.exceptions.ConnectionError:
                st.error("❌ Impossible de joindre n8n. Êtes-vous sûr que n8n est lancé sur le port 5678 ?")
                st.info("💡 Astuce : Lancez n8n avec Docker avant de tester.")
            except Exception as e:
                st.error(f"❌ Erreur inattendue : {e}")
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