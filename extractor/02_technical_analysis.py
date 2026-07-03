"""
02_technical_analysis.py -- Analyse Technique des Actions de la BRVM
Auteur : Gerard KOUADIO
Description : Calcule les indicateurs boursiers clés (RSI, MACD, Bandes de Bollinger, 
              Moyennes Mobiles) pour l'ensemble des titres du portefeuille.
"""
import pandas as pd
import numpy as np
from pathlib import Path

# ============================================================
# FONCTIONS DE CALCUL DES INDICATEURS
# ============================================================

def calculer_rsi(serie_prix, periode=14):
    """Calcule l'indice de force relative (Relative Strength Index)."""
    variation = serie_prix.diff()
    gains = variation.where(variation > 0, 0).rolling(periode).mean()
    pertes = (-variation.where(variation < 0, 0)).rolling(periode).mean()
    force_relative = gains / (pertes + 1e-10) # 1e-10 pour éviter la division par zéro
    return 100 - (100 / (1 + force_relative))


def calculer_macd(serie_prix, rapide=12, lent=26, lissage=9):
    """Calcule la ligne MACD, la ligne de signal et l'histogramme."""
    ema_rapide = serie_prix.ewm(span=rapide).mean()
    ema_lente = serie_prix.ewm(span=lent).mean()
    ligne_macd = ema_rapide - ema_lente
    ligne_signal = ligne_macd.ewm(span=lissage).mean()
    histogramme = ligne_macd - ligne_signal
    return ligne_macd, ligne_signal, histogramme


def calculer_bollinger(serie_prix, periode=20, ecart_type=2):
    """Calcule les Bandes de Bollinger (Moyenne, Haute et Basse)."""
    moyenne_mobile = serie_prix.rolling(periode).mean()
    volatilité = serie_prix.rolling(periode).std()
    bande_haute = moyenne_mobile + ecart_type * volatilité
    bande_basse = moyenne_mobile - ecart_type * volatilité
    return moyenne_mobile, bande_haute, bande_basse


def ajouter_indicateurs_techniques(df_titre):
    """Ajoute tous les indicateurs à un DataFrame contenant les prix d'un seul titre."""
    df_titre = df_titre.sort_values("date").copy()
    prix_cloture = df_titre["close"]
    
    # Moyennes Mobiles (Tendance court, moyen et long terme)
    df_titre["ma_5"]  = prix_cloture.rolling(5).mean()
    df_titre["ma_20"] = prix_cloture.rolling(20).mean()
    df_titre["ma_50"] = prix_cloture.rolling(50).mean()
    
    # Calcul du RSI
    df_titre["rsi_14"] = calculer_rsi(prix_cloture, 14)
    
    # Calcul du MACD
    df_titre["macd"], df_titre["macd_signal"], df_titre["macd_hist"] = calculer_macd(prix_cloture)
    
    # Calcul des Bandes de Bollinger
    df_titre["bb_middle"], df_titre["bb_upper"], df_titre["bb_lower"] = calculer_bollinger(prix_cloture)
    
    # Génération des Signaux Visuels
    # Tendance : au-dessus ou en-dessous de la moyenne mobile 50 jours
    df_titre["ma_signal"] = np.where(df_titre["ma_20"] > df_titre["ma_50"], "above", "below")
    
    # Signal RSI (Sur-vendu < 30, Sur-acheté > 70)
    df_titre["rsi_signal"] = np.where(df_titre["rsi_14"] < 30, "oversold",
                             np.where(df_titre["rsi_14"] > 70, "overbought", "neutral"))
    
    # Signal Bollinger (Sortie des bandes)
    df_titre["bb_signal"] = np.where(prix_cloture < df_titre["bb_lower"], "oversold",
                            np.where(prix_cloture > df_titre["bb_upper"], "overbought", "neutral"))
    
    # Rendements quotidiens et Volatilité
    df_titre["return_pct"] = prix_cloture.pct_change() * 100
    df_titre["volatility_20d"] = df_titre["return_pct"].rolling(20).std()
    
    return df_titre

# ============================================================
# PROGRAMME PRINCIPAL
# ============================================================

def main():
    chemin_fichier = Path("data/processed/brvm_prices.parquet")
    
    if not chemin_fichier.exists():
        print(f"!!! ERREUR : Le fichier {chemin_fichier} est introuvable. Exécutez d'abord le script 01.")
        return

    # Chargement des données de prix
    donnees_prix = pd.read_parquet(chemin_fichier)

    # Assurer que l'index ne pollue pas la colonne
    donnees_prix = donnees_prix.reset_index(drop=True)

    if "ticker" not in donnees_prix.columns:
        print("!!! ERREUR : La colonne 'ticker' est introuvable.")
        return

    # Forcer le type en chaîne de caractères propre
    donnees_prix["ticker"] = donnees_prix["ticker"].astype(str).str.strip()

    print("   [1/2] Calcul des indicateurs techniques par action...")
    
    # Correction de l'agrégation : boucle sécurisée plutôt qu'un .apply() risqué
    liste_df_enrichis = []
    for ticker, group in donnees_prix.groupby("ticker"):
        df_calcule = ajouter_indicateurs_techniques(group)
        df_calcule["ticker"] = ticker # Sécurisation absolue du nom du ticker
        liste_df_enrichis.append(df_calcule)
        
    donnees_enrichies = pd.concat(liste_df_enrichis, ignore_index=True)

    # Nettoyage final des colonnes dupliquées
    donnees_enrichies = donnees_enrichies.loc[:, ~donnees_enrichies.columns.duplicated()]

    # Sauvegarde du fichier complet pour l'historique graphique
    donnees_enrichies.to_parquet("data/processed/brvm_technical.parquet", index=False)
    
    # Création du Snapshot (dernière ligne connue de chaque action)
    derniers_points = donnees_enrichies.sort_values("date").groupby("ticker", as_index=False).tail(1).copy()
    derniers_points.to_parquet("data/processed/brvm_latest.parquet", index=False)
    
    print(f"\n[OK] Analyse technique terminée avec succès. Tickers valides générés : {donnees_enrichies['ticker'].unique()}")
    
    # Affichage du résumé final
    print("\n[OK] Analyse technique terminée avec succès :")
    print(f"   Lignes traitées :    {len(donnees_enrichies):,}")
    print(f"   Indicateurs ajoutés : MA(5,20,50), RSI(14), MACD, Bollinger(20,2)")
    print(f"   Actions analysées :  {len(derniers_points)}")
    
    # Statistiques de marché
    if "rsi_signal" in derniers_points.columns:
        sur_vendues = derniers_points[derniers_points["rsi_signal"] == "oversold"]
        sur_achetees = derniers_points[derniers_points["rsi_signal"] == "overbought"]
        print(f"   Opportunités d'achat (RSI < 30) : {len(sur_vendues)}")
        print(f"   Risques de correction (RSI > 70) : {len(sur_achetees)}")

if __name__ == "__main__":
    main()