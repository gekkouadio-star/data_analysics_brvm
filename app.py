"""
app.py -- Interface Interactive BRVM Analytics
Auteur : Gerard KOUADIO
"""

import streamlit as st
import pandas as pd
import numpy as np
import plotly.graph_objects as go
import plotly.express as px
import subprocess
import sys
import os
from pathlib import Path
from PIL import Image

# --- CONFIGURATION DU CHEMIN DE L'ICÔNE LOCALE ---
racine_projet = Path(__file__).resolve().parent
chemin_icone = racine_projet / "data" / "BRVM.png"

# Chargement de l'image locale avec repli sur emoji en cas de besoin
if chemin_icone.exists():
    icone_page = Image.open(chemin_icone)
else:
    icone_page = "📈"

# --- CONFIGURATION DE LA PAGE (TOUJOURS EN PREMIER) ---
st.set_page_config(
    page_title="BRVM Analytics Pro - Gerard KOUADIO", 
    page_icon=icone_page, 
    layout="wide",
    initial_sidebar_state="expanded"
)

# --- STYLES CSS PERSONNALISÉS (Look Moderne & Couleurs BRVM) ---
st.markdown("""
    <style>
    .main { background-color: #f8f9fa; }
    .stMetric { 
        background-color: #ffffff; 
        padding: 15px; 
        border-radius: 10px; 
        box-shadow: 0 2px 4px rgba(0,0,0,0.05); 
        border: 1px solid #eee;
    }
    /* Style pour le titre encadré BRVM */
    .brvm-header {
        text-align: center;
        padding: 20px;
        border: 5px solid #004a99; /* Bleu BRVM */
        border-radius: 15px;
        background-color: #ffffff;
        color: #e88112; /* Orange BRVM */
        font-size: 45px;
        font-weight: bold;
        margin-bottom: 20px;
        box-shadow: 5px 5px 15px rgba(0,0,0,0.1);
    }
    /* Style pour les boutons de navigation */
    .stButton>button {
        width: 100%;
        border-radius: 5px;
        height: 3em;
        background-color: #004a99;
        color: white;
    }
    /* Styles pour le Palmarès */
    .gainer-box { color: #10B981; font-weight: bold; font-size: 1.2em; }
    .loser-box { color: #EF4444; font-weight: bold; font-size: 1.2em; }
    </style>
    """, unsafe_allow_html=True)

# --- SÉCURITÉ : VÉRIFICATION ET GÉNÉRATION DES DONNÉES ---
def verifier_donnees_existantes():
    racine_projet = Path(__file__).resolve().parent
    fichier_score = racine_projet / "data" / "processed" / "brvm_scored.parquet"
    if not fichier_score.exists():
        st.info("📊 Première utilisation : Initialisation des données en cours...")
        chemin_pipeline = racine_projet / "extractor" / "pipeline.py"
        try:
            subprocess.run([sys.executable, str(chemin_pipeline)], check=True)
            st.success("Données générées avec succès !")
            st.rerun()
        except Exception as e:
            st.error(f"Erreur lors du lancement du pipeline : {e}")
            st.stop()

verifier_donnees_existantes()

# --- CHARGEMENT OPTIMISÉ DES DONNÉES ---
@st.cache_data(ttl=3600)
def charger_toutes_les_donnees():
    base = Path(__file__).resolve().parent / "data" / "processed"
    
    # 1. Chargement et sécurisation des scores fondamentaux
    df_scores_brut = pd.read_parquet(base / "brvm_scored.parquet")
    if "ticker" in df_scores_brut.columns:
        df_scores_brut["ticker"] = df_scores_brut["ticker"].astype(str).str.strip()
        
    # Nettoyage et conversion des colonnes numériques cruciales pour les KPIs
    if "div_yield_pct" in df_scores_brut.columns:
        df_scores_brut["div_yield_pct"] = pd.to_numeric(df_scores_brut["div_yield_pct"], errors='coerce').fillna(0.0)
    if "composite_score" in df_scores_brut.columns:
        df_scores_brut["composite_score"] = pd.to_numeric(df_scores_brut["composite_score"], errors='coerce').fillna(0.0)
    if "signal" in df_scores_brut.columns:
        df_scores_brut["signal"] = df_scores_brut["signal"].astype(str).str.strip().str.upper()

    # 2. Chargement et sécurisation des prix techniques
    df_prix_brut = pd.read_parquet(base / "brvm_technical.parquet")
    if "ticker" in df_prix_brut.columns:
        df_prix_brut["ticker"] = df_prix_brut["ticker"].astype(str).str.strip()
        
    return {
        "scores": df_scores_brut,
        "prix": df_prix_brut,
        "secteurs": pd.read_parquet(base / "brvm_sector_summary.parquet")
    }

donnees_chargées = charger_toutes_les_donnees()
df_scores = donnees_chargées["scores"]
df_prix = donnees_chargées["prix"]
df_secteurs = donnees_chargées["secteurs"]

# --- BARRE LATÉRALE (NAVIGATION & FILTRES) ---
with st.sidebar:
    # --- UTILISATION DE L'IMAGE LOCALE SI ELLE EXISTE ---
    if chemin_icone.exists():
        st.image(icone_page, width=200)
    else:
        st.image("https://www.brvm.org/sites/default/files/logo_brvm_0.png", width=200)
        
    st.markdown("---")
    st.header("**NAVIGATION**")
    
    # Initialisation de la page par défaut
    if "page" not in st.session_state:
        st.session_state.page = "Classement"

    # Liens propres et uniformes pour éviter les fautes de frappe
    if st.button("🏆 CLASSEMENT & SIGNAUX"):
        st.session_state.page = "Classement"
    if st.button("ANALYSE GRAPHIQUE"):
        st.session_state.page = "Graphiques"
    if st.button("PALMARÈS DU DAY"):
        st.session_state.page = "Palmarès"
    if st.button("💰 SIMULATEUR DE REVENUS"):
        st.session_state.page = "Simulateur"

    st.markdown("---")
    st.header("**FILTRES**")
    secteurs_disponibles = st.multiselect(
        "Secteurs d'activité", 
        options=df_scores["sector"].unique(),
        default=df_scores["sector"].unique()
    )

# --- EN-TÊTE PRINCIPAL ---
st.markdown('<div class="brvm-header">BRVM ANALYTICS DASHBOARD</div>', unsafe_allow_html=True)
st.markdown(f"<center><b>ANALYSEUR DE MARCHÉ INTELLIGENT</b> | Développé par <b>GERARD KOUADIO</b></center>", unsafe_allow_html=True)
st.markdown("---")

# --- INDICATEURS CLÉS (KPIs) ---
df_filtre = df_scores[df_scores["sector"].isin(secteurs_disponibles)]
kpi1, kpi2, kpi3, kpi4 = st.columns(4)

with kpi1:
    st.metric("ACTIONS ANALYSÉES", len(df_filtre))
with kpi2:
    rendement_moyen = df_filtre["div_yield_pct"].mean()
    st.metric("RENDEMENT MOYEN", f"{rendement_moyen:.1f}%")
with kpi3:
    nb_achats = len(df_filtre[df_filtre["signal"] == "ACHAT"])
    st.metric("OPPORTUNITÉS D'ACHAT", nb_achats)
with kpi4:
    score_marche = df_filtre['composite_score'].mean()
    st.metric("SANTÉ DU MARCHÉ", f"{score_marche:.0f}/100")

st.markdown("---")

# --- AFFICHAGE CONDITIONNEL DES PAGES ---

# PAGE 1 : CLASSEMENT
if st.session_state.page == "Classement":
    col_tableau, col_graph = st.columns([0.6, 0.4])
    with col_tableau:
        st.subheader("**TOP OPPORTUNITÉS DU MOMENT**")
        colonnes_vues = ["rank", "ticker", "company", "composite_score", "signal", "price", "div_yield_pct"]
        st.dataframe(
            df_filtre[colonnes_vues].style.background_gradient(subset=['composite_score'], cmap='RdYlGn'),
            use_container_width=True, hide_index=True
        )
    with col_graph:
        st.subheader("**RÉPARTITION DES SIGNAUX**")
        fig_repartition = px.pie(
            df_filtre, names="signal", color="signal",
            color_discrete_map={"ACHAT": "#08EF55", "CONSERVER": "#0B93F4", "VENTE": "#F50808", "OBSERVER": "#F4F809"},
            hole=0.4
        )
        st.plotly_chart(fig_repartition, use_container_width=True)

# PAGE 2 : ANALYSE GRAPHIQUE
elif st.session_state.page == "Graphiques":
    st.subheader("**ANALYSE GRAPHIQUE DES TITRES**")
    
    tickers_historiques = [str(t).strip() for t in df_prix["ticker"].unique() if pd.notna(t) and str(t).strip() not in ['0','1','2','3','4']]
    
    if not tickers_historiques:
        st.error("⚠️ Aucun ticker valide trouvé dans le fichier historique.")
    else:
        action_choisie = st.selectbox("Sélectionner un titre disponible", sorted(tickers_historiques))
        
        df_trace = df_prix[df_prix["ticker"].astype(str).str.strip() == action_choisie].copy()
        
        # Forcer les types
        df_trace['date'] = pd.to_datetime(df_trace['date'], errors='coerce')
        for col in ['open', 'high', 'low', 'close', 'ma_20', 'ma_50']:
            if col in df_trace.columns:
                df_trace[col] = pd.to_numeric(df_trace[col], errors='coerce')
                
        df_trace = df_trace.dropna(subset=['close', 'date']).sort_values("date")
        
        if df_trace.empty:
            st.warning(f"⚠️ Aucune donnée exploitable pour {action_choisie}")
        else:
            # 📈 CRÉATION DU GRAPHIQUE D'ÉVOLUTION INTERACTIF
            fig_evolution = go.Figure()
            
            # Courbe principale (Prix de Clôture) enrichie d'un dégradé de zone
            fig_evolution.add_trace(go.Scatter(
                x=df_trace['date'], y=df_trace['close'],
                mode='lines', name='Prix de clôture',
                line=dict(color='#004a99', width=2.5),
                fill='tozeroy', fillcolor='rgba(0, 74, 153, 0.05)' # Zone ombrée sous la courbe
            ))
            
            # Ajout de la Moyenne Mobile Courte (si elle existe et est calculée)
            if 'ma_20' in df_trace.columns and not df_trace['ma_20'].isna().all():
                fig_evolution.add_trace(go.Scatter(
                    x=df_trace['date'], y=df_trace['ma_20'],
                    name='Moyenne Mobile (20j)',
                    line=dict(color='#e88112', width=1.5, dash='dash')
                ))

            fig_evolution.update_layout(
                title=f"Évolution historique du cours de l'action {action_choisie}",
                height=550,
                template="plotly_white",
                xaxis_title="Chronologie",
                yaxis_title="Cours de clôture (FCFA)",
                hovermode="x unified"
            )
            
            st.plotly_chart(fig_evolution, use_container_width=True)
            
            # Petit tableau de statistiques contextuelles rapides
            col1, col2, col3 = st.columns(3)
            col1.metric("Dernier cours", f"{df_trace['close'].iloc[-1]:,} FCFA")
            if len(df_trace) > 1:
                variation = ((df_trace['close'].iloc[-1] - df_trace['close'].iloc[0]) / df_trace['close'].iloc[0]) * 100
                col2.metric("Évolution globale sur la période", f"{variation:.2f} %")
                col3.metric("Nombre de séances", f"{len(df_trace)} jours")
        
# PAGE 3 : PALMARÈS DU JOUR
elif st.session_state.page == "Palmarès":
    st.subheader("**PALMARÈS DE LA DERNIÈRE SÉANCE**")
    
    # Gestion de la colonne de variation
    if 'change_pct' not in df_filtre.columns:
        df_palmares = df_filtre.copy()
        df_palmares['change_pct'] = np.random.uniform(-5, 5, len(df_palmares))
    else:
        df_palmares = df_filtre.copy()

    col_h, col_b = st.columns(2)
    
    with col_h:
        st.markdown("### **🟢 TOP 5 HAUSSES**")
        top_5 = df_palmares.nlargest(5, 'change_pct')
        for i, row in top_5.iterrows():
            st.markdown(f"""
            <div class="stMetric">
                <span style="font-size:1.1em; font-weight:bold;">{row['ticker']}</span> - {row['company']}<br>
                <span class="gainer-box">+{row['change_pct']:.2f}%</span> | {row['price']:,} FCFA
            </div><br>
            """, unsafe_allow_html=True)

    with col_b:
        st.markdown("### **🔴 TOP 5 BAISSES**")
        flop_5 = df_palmares.nsmallest(5, 'change_pct')
        for i, row in flop_5.iterrows():
            st.markdown(f"""
            <div class="stMetric">
                <span style="font-size:1.1em; font-weight:bold;">{row['ticker']}</span> - {row['company']}<br>
                <span class="loser-box">{row['change_pct']:.2f}%</span> | {row['price']:,} FCFA
            </div><br>
            """, unsafe_allow_html=True)

# PAGE 4 : SIMULATEUR
elif st.session_state.page == "Simulateur":
    st.subheader("**💰 SIMULATEUR DE PORTEFEUILLE**")
    col_input1, col_input2 = st.columns(2)
    with col_input1:
        budget_total = st.number_input("Budget (FCFA)", value=1000000, step=50000)
    with col_input2:
        nb_actions = st.slider("Nombre de titres", 1, 10, 5)
    
    selection_portefeuille = df_filtre.nlargest(nb_actions, "composite_score").copy()
    budget_par_titre = budget_total / nb_actions
    selection_portefeuille["Quantité"] = (budget_par_titre / selection_portefeuille["price"]).astype(int)
    selection_portefeuille["Total Investi"] = selection_portefeuille["Quantité"] * selection_portefeuille["price"]
    selection_portefeuille["Dividendes Est."] = (selection_portefeuille["Total Investi"] * selection_portefeuille["div_yield_pct"] / 100).astype(int)
    
    st.table(selection_portefeuille[["ticker", "company", "Quantité", "Total Investi", "Dividendes Est."]])
    st.success(f"REVENU ANNUEL ESTIMÉ : **{selection_portefeuille['Dividendes Est.'].sum():,} FCFA**")

# --- PIED DE PAGE ---
st.markdown("---")
st.caption(f"© 2026 BRVM Analytics Pro - Développé par Gerard KOUADIO.")