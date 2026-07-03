"""
01_fetch_data.py -- Collecte Automatisée des Données Boursières BRVM
Auteur : Gerard KOUADIO
Description : Télécharge les fondamentaux et l'historique des prix en utilisant 
              Le multithreading pour diviser le temps d'exécution par 5.
"""

import pandas as pd
import numpy as np
import time
import re
from pathlib import Path
from datetime import datetime
from concurrent.futures import ThreadPoolExecutor # Moteur pour le travail en parallèle

import requests
import urllib3
# Désactive les alertes de sécurité pour les sites dont les certificats sont mal configurés
urllib3.disable_warnings(urllib3.exceptions.InsecureRequestWarning)
from bs4 import BeautifulSoup

# Configuration de la session de navigation pour simuler un humain
navigateur = requests.Session()
ENTETES_NAVIGATEUR = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/120.0.0.0 Safari/537.36",
    "Accept-Language": "fr-FR,fr;q=0.9,en;q=0.8",
}
navigateur.headers.update(ENTETES_NAVIGATEUR)

# --- DICTIONNAIRES DE RÉFÉRENCE ---
# Codes utilisés par Sika Finance pour identifier les actions
SIKA_CODES = {
    "SNTS": "SNTS.sn", "ORAC": "ORAC.ci", "SGBC": "SGBC.ci", "ECOC": "ECOC.ci",
    "SIBC": "SIBC.ci", "SLBC": "SLBC.ci", "UNLC": "UNLC.ci", "ETIT": "ETIT.tg",
    "CBIBF":"CBIBF.bf","BICC": "BICC.ci", "STBC": "STBC.ci", "BOAC": "BOAC.ci",
    "NSBC": "NSBC.ci", "BOAB": "BOAB.bj", "CFAC": "CFAC.ci", "BICB": "BICB.bj",
    "ORGT": "ORGT.tg", "BOAS": "BOAS.sn", "BOABF":"BOABF.bf","SPHC": "SPHC.ci",
    "ONTBF":"ONTBF.bf","SOGC": "SOGC.ci", "CIEC": "CIEC.ci", "TTLC": "TTLC.ci",
    "PALC": "PALC.ci", "SHEC": "SHEC.ci", "BOAM": "BOAM.ml", "SDSC": "SDSC.ci",
    "SDCC": "SDCC.ci", "PRSC": "PRSC.ci", "SEMC": "SEMC.ci", "FTSC": "FTSC.ci",
    "UNXC": "UNXC.ci", "SVOC": "SVOC.ci", "TTLS": "TTLS.sn", "SMBC": "SMBC.ci",
    "BNBC": "BNBC.ci", "NEIC": "NEIC.ci", "SAFC": "SAFC.ci", "STAC": "STAC.ci",
    "NTLC": "NTLC.ci", "TTRC": "TTRC.ci", "ABJC": "ABJC.ci", "SIVC": "SIVC.ci",
    "CABC": "CABC.ci", "MVOM": "MVOM.ci", "LNBB": "LNBB.bj",
}

# Informations détaillées sur les entreprises BRVM
BRVM_REF = {
    "SNTS":  {"nom": "SONATEL",                 "secteur": "Telecom"},
    "ORAC":  {"nom": "ORANGE CI",               "secteur": "Telecom"},
    "SGBC":  {"nom": "SGBCI",                   "secteur": "Banque"},
    "ECOC":  {"nom": "ECOBANK CI",              "secteur": "Banque"},
    "SIBC":  {"nom": "SIB",                     "secteur": "Banque"},
    "SLBC":  {"nom": "SOLIBRA",                 "secteur": "Industrie"},
    "UNLC":  {"nom": "UNILEVER CI",             "secteur": "Industrie"},
    "ETIT":  {"nom": "ECOBANK TG",              "secteur": "Banque"},
    "CBIBF": {"nom": "CORIS BANK INTL",         "secteur": "Banque"},
    "BICC":  {"nom": "BICICI",                  "secteur": "Banque"},
    "STBC":  {"nom": "SITAB",                   "secteur": "Industrie"},
    "BOAC":  {"nom": "BOA CI",                  "secteur": "Banque"},
    "NSBC":  {"nom": "NSIA BANQUE",             "secteur": "Banque"},
    "BOAB":  {"nom": "BOA BENIN",               "secteur": "Banque"},
    "CFAC":  {"nom": "CFAO MOTORS CI",          "secteur": "Distribution"},
    "BICB":  {"nom": "BIIC BENIN",              "secteur": "Banque"},
    "ORGT":  {"nom": "ORAGROUP TG",             "secteur": "Banque"},
    "BOAS":  {"nom": "BOA SENEGAL",             "secteur": "Banque"},
    "BOABF": {"nom": "BOA BURKINA FASO",        "secteur": "Banque"},
    "SPHC":  {"nom": "SAPH CI",                 "secteur": "Agriculture"},
    "ONTBF": {"nom": "ONATEL BF",               "secteur": "Telecom"},
    "SOGC":  {"nom": "SOGB CI",                 "secteur": "Agriculture"},
    "CIEC":  {"nom": "CIE CI",                  "secteur": "Services publics"},
    "TTLC":  {"nom": "TOTALENERGIES CI",        "secteur": "Energie"},
    "PALC":  {"nom": "PALM CI",                 "secteur": "Agriculture"},
    "SHEC":  {"nom": "VIVO ENERGY CI",          "secteur": "Energie"},
    "BOAM":  {"nom": "BOA MALI",                "secteur": "Banque"},
    "SDSC":  {"nom": "AGL (ex-BOLLORE)",        "secteur": "Transport"},
    "SDCC":  {"nom": "SODECI",                  "secteur": "Services publics"},
    "PRSC":  {"nom": "TRACTAFRIC MOTORS CI",    "secteur": "Distribution"},
    "SEMC":  {"nom": "CROWN SIEM",              "secteur": "Assurance"},
    "FTSC":  {"nom": "FILTISAC CI",             "secteur": "Industrie"},
    "UNXC":  {"nom": "UNIWAX CI",               "secteur": "Industrie"},
    "SVOC":  {"nom": "SUCRIVOIRE",              "secteur": "Agriculture"},
    "TTLS":  {"nom": "TOTAL SENEGAL",           "secteur": "Energie"},
    "SMBC":  {"nom": "SMB CI",                  "secteur": "Banque"},
    "BNBC":  {"nom": "BERNABE CI",              "secteur": "Distribution"},
    "NEIC":  {"nom": "NEI-CEDA CI",             "secteur": "Industrie"},
    "SAFC":  {"nom": "SAFCA CI",                "secteur": "Finance"},
    "STAC":  {"nom": "SETAO CI",                "secteur": "Industrie"},
    "NTLC":  {"nom": "NESTLE CI",               "secteur": "Industrie"},
    "TTRC":  {"nom": "TRACTAFRIC CI",           "secteur": "Distribution"},
    "ABJC":  {"nom": "SERVAIR ABIDJAN",         "secteur": "Distribution"},
    "SIVC":  {"nom": "AIR LIQUIDE CI",          "secteur": "Industrie"},
    "CABC":  {"nom": "SICABLE CI",              "secteur": "Industrie"},
    "MVOM":  {"nom": "MOVIS CI",                "secteur": "Transport"},
    "LNBB":  {"nom": "LOTERIE DU BENIN",        "secteur": "Autres"},
}

# --- OUTILS DE NETTOYAGE ---

def convertir_texte_en_nombre(texte):
    """Transforme les textes boursiers (ex: '1.5M') en nombres réels (1500000.0)."""
    if not texte or texte.strip() in ("-", "n/a", "N/A", ""): return None
    texte = texte.strip().replace(",", "").replace("%", "").replace("\xa0", "")
    multiplicateurs = {"T": 1e12, "B": 1e9, "M": 1e6, "K": 1e3}
    dernier_caractere = texte[-1]
    facteur = multiplicateurs.get(dernier_caractere, 1)
    if dernier_caractere in multiplicateurs: texte = texte[:-1]
    try: return float(texte) * facteur
    except: return None

def convertir_nombre_francais(texte):
    """Nettoie les nombres au format français (virgule, espaces insécables)."""
    if not texte or texte.strip() in ("-", ""): return None
    texte = texte.strip().replace("\xa0", "").replace(" ", "").replace(",", ".")
    try: return float(texte.replace("%", ""))
    except: return None

# --- FONCTIONS DE SCRAPING (EXTRACTION) ---

def extraire_liste_actions():
    """Télécharge la liste de base des entreprises cotées à la BRVM."""
    url = "https://stockanalysis.com/list/ivory-coast-stock-exchange/"
    reponse = navigateur.get(url, verify=False, timeout=20)
    reponse.raise_for_status()
    soupe = BeautifulSoup(reponse.text, "html.parser")
    tableau = soupe.find("table")
    enregistrements = []
    
    for ligne in tableau.find_all("tr")[1:]:
        cellules = ligne.find_all("td")
        if len(cellules) >= 7:
            symbole = cellules[1].get_text(strip=True)
            enregistrements.append({
                "ticker": symbole,
                "company": cellules[2].get_text(strip=True),
                "market_cap": convertir_texte_en_nombre(cellules[3].get_text(strip=True)),
                "price": convertir_texte_en_nombre(cellules[4].get_text(strip=True)),
                "change_pct": convertir_texte_en_nombre(cellules[5].get_text(strip=True)),
                "revenue": convertir_texte_en_nombre(cellules[6].get_text(strip=True)),
            })
    
    df = pd.DataFrame(enregistrements)
    # Ajout du nom complet et du secteur via notre dictionnaire interne
    df["company"] = df["ticker"].map(lambda t: BRVM_REF.get(t, {}).get("nom", t))
    df["sector"] = df["ticker"].map(lambda t: BRVM_REF.get(t, {}).get("secteur", "Autres"))
    return df

def extraire_statistiques_fondamentales(ticker):
    """Récupère les ratios financiers (P/E, Dividende, ROE) pour une action."""
    stats = {}
    try:
        url = f"https://stockanalysis.com/quote/brvm/{ticker}/statistics/"
        r = navigateur.get(url, timeout=10)
        soupe = BeautifulSoup(r.text, "html.parser")
        for ligne in soupe.find_all("tr"):
            cellules = ligne.find_all("td")
            if len(cellules) == 2:
                cle, valeur = cellules[0].text.lower(), cellules[1].text
                if "pe ratio" == cle: stats["pe_ratio"] = convertir_texte_en_nombre(valeur)
                elif "forward pe" == cle: stats["forward_pe"] = convertir_texte_en_nombre(valeur)
                elif "pb ratio" == cle: stats["pb_ratio"] = convertir_texte_en_nombre(valeur)
                elif "return on equity" in cle: stats["roe_pct"] = convertir_texte_en_nombre(valeur)
                elif "earnings per share" in cle: stats["eps"] = convertir_texte_en_nombre(valeur)
                elif cle.startswith("beta"): stats["beta"] = convertir_texte_en_nombre(valeur)
                elif "relative strength" in cle: stats["rsi_14"] = convertir_texte_en_nombre(valeur)
                elif "book value" in cle: stats["book_value"] = convertir_texte_en_nombre(valeur)
                elif "dividend yield" == cle: stats["div_yield_pct"] = convertir_texte_en_nombre(valeur)
    except: pass
    return stats

def extraire_historique_prix(ticker):
    """Télécharge l'historique complet des prix depuis l'interface historique de Sika Finance."""
    code_sika = SIKA_CODES.get(ticker)
    if not code_sika: 
        return None
    try:
        # On définit une plage large : du 01/01/2023 au 31/12/2026 pour récupérer tout l'historique disponible
        url = f"https://www.sikafinance.com/marches/historiques/{code_sika}"
        parametres = {
            "range": "custom",
            "from": "01/01/2023",
            "to": "31/12/2026",
            "isPro": "true"
        }
        
        # On passe les paramètres dans la requête GET
        r = navigateur.get(url, params=parametres, timeout=15)
        soupe = BeautifulSoup(r.text, "html.parser")
        tableau = soupe.find("table")
        
        if not tableau:
            return None
            
        historique = []
        for ligne in tableau.find_all("tr")[1:]:
            c = [td.text.strip() for td in ligne.find_all("td")]
            if len(c) >= 6:
                try:
                    historique.append({
                        "date": datetime.strptime(c[0], "%d/%m/%Y").date(), 
                        "close": convertir_nombre_francais(c[1]), 
                        "low": convertir_nombre_francais(c[2]), 
                        "high": convertir_nombre_francais(c[3]), 
                        "open": convertir_nombre_francais(c[4]), 
                        "volume": convertir_nombre_francais(c[5]), 
                        "ticker": ticker
                    })
                except:
                    continue # Ignore une ligne mal formatée (ex: en-tête dupliqué)
                
        df_hist = pd.DataFrame(historique)
        
        if not df_hist.empty:
            # Nettoyage et conversion numérique de sécurité
            colonnes_prix = ['close', 'low', 'high', 'open', 'volume']
            for col in colonnes_prix:
                if col in df_hist.columns:
                    if df_hist[col].dtype == 'object':
                        df_hist[col] = df_hist[col].astype(str).str.replace(r'\s+', '', regex=True)
                    df_hist[col] = pd.to_numeric(df_hist[col], errors='coerce')
            
            df_hist = df_hist.dropna(subset=['close', 'date'])
            
        return df_hist
    except Exception as e: 
        print(f"Erreur historique pour {ticker}: {e}")
        return None

# --- PROGRAMME PRINCIPAL ---

def main():
    # Préparation des dossiers de stockage
    Path("data/raw").mkdir(parents=True, exist_ok=True)
    Path("data/processed").mkdir(parents=True, exist_ok=True)
    
    # 1. Récupération de la liste des entreprises
    liste_actions = extraire_liste_actions()
    tous_les_tickers = liste_actions["ticker"].tolist() # On limite aux 25 premières pour le test
    
    # 2. Scraping PARALLÈLE des ratios (Gain de temps massif)
    print(f"--- Extraction des Stats (Parallèle) pour {len(tous_les_tickers)} actions ---")
    with ThreadPoolExecutor(max_workers=5) as moteur:
        resultats_stats = list(moteur.map(extraire_statistiques_fondamentales, tous_les_tickers))
    
    dico_stats = dict(zip(tous_les_tickers, resultats_stats))
    
    # Fusion des informations dans le tableau principal
    donnees_fondamentales = liste_actions.head(25).copy()
    for t in tous_les_tickers:
        stats_trouvees = dico_stats.get(t, {})
        for cle, valeur in stats_trouvees.items(): 
            donnees_fondamentales.loc[donnees_fondamentales["ticker"] == t, cle] = valeur
    
    # Sauvegarde des fondamentaux
    donnees_fondamentales.to_csv("data/raw/brvm_fundamentals.csv", index=False)
    donnees_fondamentales.to_parquet("data/processed/brvm_fundamentals.parquet", index=False)

    # 3. Scraping PARALLÈLE des prix historiques
    print(f"--- Extraction de l'historique des prix (Parallèle) ---")
    with ThreadPoolExecutor(max_workers=5) as moteur:
        resultats_prix = list(moteur.map(extraire_historique_prix, tous_les_tickers))
    
    # Nettoyage des listes vides et regroupement
    liste_prix_propre = [df for df in resultats_prix if df is not None]
    if liste_prix_propre:
        prix_complets = pd.concat(liste_prix_propre, ignore_index=True)
        # Sauvegarde des prix
        prix_complets.to_csv("data/raw/brvm_prices.csv", index=False)
        prix_complets.to_parquet("data/processed/brvm_prices.parquet", index=False)
        print(f"Succès : {len(prix_complets)} lignes de prix récupérées.")

if __name__ == "__main__":
    temps_debut = time.time()
    main()
    temps_final = time.time() - temps_debut
    print(f"Pipeline terminé ! Temps total : {temps_final:.2f} secondes")