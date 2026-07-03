"""
03_scoring.py -- Système de Notation et Recommandations Boursières (BRVM)
Auteur : Gerard KOUADIO
Description : Fusionne les données fondamentales et techniques pour attribuer 
              une note de 0 à 100 et générer des signaux d'achat/vente.
"""
import pandas as pd
import numpy as np
from pathlib import Path

# ============================================================
# LOGIQUE DE SCORING (CALCUL DES NOTES)
# ============================================================

def normaliser_donnees(donnees_entree, plus_bas_est_mieux=False):
    """Transforme une colonne de chiffres en une note de 0 à 100."""
    
    # SECURITÉ : On s'assure que l'entrée est une Series Pandas
    # Si c'est un entier (cas du .get(col, 0)), on le convertit en série
    if not isinstance(donnees_entree, pd.Series):
        serie = pd.Series(donnees_entree)
    else:
        serie = donnees_entree

    # Nettoyage : on convertit en nombre et on remplace les vides par la médiane
    valeurs = pd.to_numeric(serie, errors='coerce')
    
    # Calcul de la médiane pour remplir les vides (si la série n'est pas vide)
    valeur_remplissage = valeurs.median() if not valeurs.dropna().empty else 0
    valeurs = valeurs.fillna(valeur_remplissage)
    
    # Si un chiffre bas est une bonne nouvelle (ex: le PER), on inverse la logique
    if plus_bas_est_mieux:
        valeurs = -valeurs
        
    v_min, v_max = valeurs.min(), valeurs.max()
    
    # Note neutre si pas de variation ou si toutes les valeurs sont identiques
    if v_max == v_min:
        return pd.Series(50, index=valeurs.index) 
    
    # Formule de normalisation standard
    return ((valeurs - v_min) / (v_max - v_min) * 100).round(0).astype(int)


def calculer_score_opportunite(df_bourse):
    """Calcule la note finale pondérée basée sur 6 critères financiers et techniques."""
    df = df_bourse.copy()
    
    # --- 1. Calcul des notes individuelles (0-100) ---
    # On passe la Series entière à la fonction
    df["note_rendement"]  = normaliser_donnees(df["div_yield_pct"] if "div_yield_pct" in df.columns else pd.Series(0, index=df.index))
    df["note_valorisation"] = normaliser_donnees(df["pe_ratio"] if "pe_ratio" in df.columns else pd.Series(20, index=df.index), plus_bas_est_mieux=True)
    df["note_rentabilite"]  = normaliser_donnees(df["roe_pct"] if "roe_pct" in df.columns else pd.Series(0, index=df.index))
    df["note_prix_comptable"] = normaliser_donnees(df["pb_ratio"] if "pb_ratio" in df.columns else pd.Series(5, index=df.index), plus_bas_est_mieux=True)
    
    # Note RSI : On récompense un RSI proche de 30 (zone d'achat sous-évaluée)
    valeur_rsi = df["rsi_14"] if "rsi_14" in df.columns else pd.Series(50, index=df.index)
    df["note_timing_rsi"]  = normaliser_donnees((valeur_rsi - 50).abs(), plus_bas_est_mieux=True)
    
    # Note Tendance : on donne un bonus si le prix est au-dessus de la moyenne mobile
    df["note_tendance"]    = np.where(df.get("ma_signal") == "above", 70, 30)
    
    # --- 2. Coefficients de pondération ---
    coefficients = {
        "rendement":  0.25, 
        "pe":         0.20, 
        "roe":        0.20, 
        "pb":         0.10, 
        "rsi":        0.15, 
        "tendance":   0.10, 
    }
    
    # Calcul de la moyenne pondérée finale
    df["composite_score"] = (
        df["note_rendement"]      * coefficients["rendement"] +
        df["note_valorisation"]   * coefficients["pe"] +
        df["note_rentabilite"]    * coefficients["roe"] +
        df["note_prix_comptable"] * coefficients["pb"] +
        df["note_timing_rsi"]     * coefficients["rsi"] +
        df["note_tendance"]       * coefficients["tendance"]
    ).round(0).astype(int)
    
    # --- 3. Attribution des Signaux ---
    df["signal"] = "OBSERVER"
    df.loc[(df["composite_score"] >= 70), "signal"] = "ACHAT"
    df.loc[(df["composite_score"] >= 55) & (df["composite_score"] < 70), "signal"] = "CONSERVER"
    df.loc[df["composite_score"] < 40, "signal"] = "VENTE"
    
    # Sécurité technique : Si l'action est en surchauffe (RSI > 75), on ne recommande pas l'achat direct
    if "rsi_14" in df.columns:
        df.loc[(df["signal"] == "ACHAT") & (df["rsi_14"] > 75), "signal"] = "CONSERVER"
    
    return df

# ============================================================
# PROGRAMME PRINCIPAL (MAIN)
# ============================================================

def main():
    chemin_fondamentaux = Path("data/processed/brvm_fundamentals.parquet")
    chemin_technique = Path("data/processed/brvm_latest.parquet")
    
    if not chemin_fondamentaux.exists():
        print("!!! ERREUR : Les données fondamentales sont absentes. Lancez le script 01.")
        return

    # 1. Chargement et nettoyage des fondamentaux
    donnees = pd.read_parquet(chemin_fondamentaux)
    
    # S'assurer que les colonnes indispensables existent, sinon les créer vides
    colonnes_a_nettoyer = ["pe_ratio", "div_yield_pct", "roe_pct", "pb_ratio"]
    for col in colonnes_a_nettoyer:
        if col not in donnees.columns:
            donnees[col] = np.nan
        donnees[col] = pd.to_numeric(donnees[col], errors="coerce")

    # 2. Fusion avec les indicateurs techniques
    if chemin_technique.exists():
        technique = pd.read_parquet(chemin_technique)
        colonnes_utiles = ["ticker", "rsi_14", "ma_signal", "volatility_20d", "return_pct", "close"]
        technique_subset = technique[[c for c in colonnes_utiles if c in technique.columns]].copy()
        
        # --- SÉCURISATION ET HARMONISATION DES TYPES POUR LE MERGE ---
        donnees["ticker"] = donnees["ticker"].astype(str).str.strip()
        technique_subset["ticker"] = technique_subset["ticker"].astype(str).str.strip()
        
        donnees = donnees.merge(technique_subset, on="ticker", how="left")
    else:
        print("   [!] Attention : Analyse technique introuvable. Mode dégradé.")
        donnees["ma_signal"] = "neutral"
        donnees["rsi_14"] = 50

    # 3. Calcul du score et classement
    print("   [1/2] Calcul des scores d'opportunités boursières...")
    resultat_final = calculer_score_opportunite(donnees)
    resultat_final = resultat_final.sort_values("composite_score", ascending=False).reset_index(drop=True)
    resultat_final["rank"] = resultat_final.index + 1 
    
    # Sauvegarde
    resultat_final.to_parquet("data/processed/brvm_scored.parquet", index=False)
    resultat_final.to_csv("data/processed/brvm_recommendations.csv", index=False)

    # --- AJOUT : EXPORT EXCEL POUR REPORTING ---
    try:
        resultat_final.to_excel("data/processed/rapport_bourse_gerard.xlsx", index=False)
        print("   [+] Rapport Excel généré : rapport_bourse_gerard.xlsx")
    except Exception as e:
        print(f"   [!] Impossible de générer l'Excel : {e}")

    # 4. Analyse par secteur
    print("   [2/2] Analyse des performances par secteur d'activité...")
    if "sector" in resultat_final.columns:
        resume_secteur = resultat_final.groupby("sector").agg(
            nb_entreprises=('ticker', 'count'),
            score_moyen=('composite_score', 'mean'),
            rendement_moyen=('div_yield_pct', 'mean')
        ).round(1).sort_values("score_moyen", ascending=False).reset_index()
        resume_secteur.to_parquet("data/processed/brvm_sector_summary.parquet", index=False)

    # --- AJOUT : ANALYSE DE DIVERSIFICATION (CORRÉLATION) ---
    print("   [+] Calcul de la matrice de corrélation des scores...")
    colonnes_score = ["note_rendement", "note_valorisation", "note_rentabilite", "note_timing_rsi", "note_tendance"]
    matrice_corr = resultat_final[colonnes_score].corr().round(2)
    matrice_corr.to_csv("data/processed/brvm_correlation_matrice.csv")

    # --- AFFICHAGE DU RAPPORT FINAL ---
    print("\n" + "="*45)
    print("   ✅ ANALYSE TERMINEE PAR GERARD KOUADIO")
    print("="*45)
    print(f"   Actions analysées : {len(resultat_final)}")
    print("-" * 35)
    for sig in ["ACHAT", "CONSERVER", "OBSERVER", "VENTE"]:
        total = (resultat_final['signal'] == sig).sum()
        print(f"   Signaux {sig:10} : {total}")
    print("-" * 35)
    
    top_3 = resultat_final.head(3)
    print(f"   🎯 Top 3 Actions : {', '.join(top_3['ticker'].tolist())}")
    print("="*45 + "\n")

if __name__ == "__main__":
    main()