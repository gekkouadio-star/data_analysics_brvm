"""
pipeline.py -- Chef d'Orchestre du Projet BRVM Analytics
Auteur : Gerard KOUADIO
Description : Ce script automatise l'exécution séquentielle de la collecte, 
              de l'analyse technique et du scoring des actions, avec une 
              étape finale de nettoyage (doublons et valeurs manquantes).
"""

import subprocess
import sys
import time
import os
import shutil
import pandas as pd
import numpy as np
from pathlib import Path

# --- CONFIGURATION DES ÉTAPES DU PIPELINE ---
ETAPES_DU_PROJET = [
    ("01_fetch_data.py",          "[1/3] ÉTAPE 1 : Récupération des données BRVM..."),
    ("02_technical_analysis.py",  "[2/3] ÉTAPE 2 : Calcul des indicateurs techniques..."),
    ("03_scoring.py",             "[3/3] ÉTAPE 3 : Calcul des scores et signaux d'achat..."),
]

# ============================================================
# LOGIQUE DE NETTOYAGE DES DONNÉES (DATA CLEANING)
# ============================================================

def nettoyer_fichiers_finaux():
    """
    Supprime les doublons purs/impurs et traite les valeurs manquantes 
    dans les fichiers générés avant que l'App ne les lise.
    """
    print("\n   🧹 [NETTOYAGE] Traitement des doublons et valeurs manquantes...")
    base_path = Path("data/processed")
    fichiers_a_nettoyer = ["brvm_scored.parquet", "brvm_technical.parquet"]

    for nom_fichier in fichiers_a_nettoyer:
        chemin = base_path / nom_fichier
        if chemin.exists():
            df = pd.read_parquet(chemin)
            
            # 1. Traitement des Doublons (Purs et Impurs)
            # On garde la ligne la plus récente pour chaque ticker
            avant = len(df)
            if 'ticker' in df.columns:
                # Si date existe, on trie pour garder le dernier prix connu
                if 'date' in df.columns:
                    df = df.sort_values(by=['ticker', 'date'])
                df = df.drop_duplicates(subset=['ticker'], keep='last')
            apres = len(df)
            
            # 2. Traitement des Valeurs Manquantes (NaN)
            # On remplace par 0 les colonnes critiques pour éviter les erreurs de type 'int'
            colonnes_zero = ['div_yield_pct', 'roe_pct', 'pe_ratio', 'pb_ratio', 'composite_score']
            for col in colonnes_zero:
                if col in df.columns:
                    df[col] = df[col].fillna(0)
            
            # Remplacement des textes manquants
            if 'sector' in df.columns:
                df['sector'] = df['sector'].fillna("Indéfini")
            
            # Sauvegarde du fichier propre
            df.to_parquet(chemin, index=False)
            print(f"      ✅ {nom_fichier} : {avant - apres} doublons supprimés.")

# ============================================================
# FONCTION PRINCIPALE DE L'ORCHESTRATEUR
# ============================================================

def executer_le_pipeline():
    """Lance la chaîne complète de traitement des données boursières."""
    
    print("\n" + "=" * 65)
    print("  🚀 BRVM ANALYTICS - ORCHESTRATEUR DE FLUX DE DONNÉES")
    print("  Propriétaire : Gerard KOUADIO")
    print("=" * 65)
    
    temps_debut_global = time.time()
    
    # --- GESTION DES CHEMINS ---
    chemin_actuel = Path(__file__).resolve()
    dossier_extractor = chemin_actuel.parent
    racine_du_projet = dossier_extractor.parent
    os.chdir(racine_du_projet)
    
    # --- NETTOYAGE PRÉALABLE DES LOGS ---
    dossier_logs = racine_du_projet / "logs"
    if dossier_logs.exists():
        shutil.rmtree(dossier_logs)
    os.makedirs(dossier_logs, exist_ok=True)

    # --- BOUCLE D'EXÉCUTION DES SCRIPTS ---
    for script_nom, message_etape in ETAPES_DU_PROJET:
        print(f"\n{message_etape}")
        chemin_complet_script = dossier_extractor / script_nom
        
        if not chemin_complet_script.exists():
            print(f"  ❌ [ERREUR] Fichier introuvable : {chemin_complet_script}")
            return False
        
        environnement = os.environ.copy()
        environnement["PYTHONIOENCODING"] = "utf-8"
        
        try:
            processus = subprocess.run(
                [sys.executable, str(chemin_complet_script)],
                capture_output=True, text=True,
                cwd=str(racine_du_projet), env=environnement, encoding="utf-8"
            )
            
            if processus.stdout:
                for ligne in processus.stdout.strip().split("\n"):
                    print(f"     {ligne}")
            
            if processus.returncode != 0:
                print(f"  ❌ [ERREUR] L'étape {script_nom} a échoué.")
                if processus.stderr:
                    print(f"     Détails :\n{processus.stderr.strip()}")
                return False
                
        except Exception as e:
            print(f"  ❌ [EXCEPTION] Erreur système : {e}")
            return False
    
    # --- ÉTAPE FINALE DE NETTOYAGE DES DONNÉES ---
    nettoyer_fichiers_finaux()
    
    # --- BILAN FINAL ---
    temps_total = time.time() - temps_debut_global
    print(f"\n" + "=" * 65)
    print(f"  ✅ [SUCCÈS] Pipeline terminé en {temps_total:.1f}s")
    print(f"  📊 Données nettoyées et prêtes dans : data/processed/")
    print(f"  💡 Pour voir le résultat, tapez : streamlit run app.py")
    print("=" * 65 + "\n")
    
    # Signal sonore Mac
    try:
        os.system('say "Analyse et nettoyage terminés Gerard"')
    except:
        pass

    return True

if __name__ == "__main__":
    if not executer_le_pipeline():
        print("  ⚠️ Le pipeline a été interrompu suite à une erreur.")
        sys.exit(1)