# BRVM Analytics Dashboard

**L'outil d'aide à la décision pour l'investisseur sur le marché financier de l'UEMOA (BRVM).**

> **Le Problème :** L'accès à une analyse financière moderne et centralisée est difficile pour l'investisseur particulier à la BRVM.
> **La Solution :** Une plateforme automatisée qui transforme des données brutes en scores d'attractivité (0-100) et signaux d'achat.

[![Live Demo](https://img.shields.io/badge/Demo-Streamlit-FF4B4B?style=for-the-badge)](https://brvm-analytics.streamlit.app)
![Python](https://img.shields.io/badge/Python-3.10+-3776AB?style=flat&logo=python&logoColor=white)
![Pandas](https://img.shields.io/badge/Pandas-150458?style=flat&logo=pandas&logoColor=white)

---

## 🌟 Valeur Ajoutée

Ce dashboard fournit une analyse complète en temps réel :

* **Scoring Multicritère :** Un score de 0 à 100 basé sur 6 indicateurs financiers et techniques.
* **Signaux Algorithmiques :** Détection automatique des opportunités (**ACHAT**, **CONSERVER**, **VENTE**).
* **Analyse Graphique :** Chandeliers japonais avec moyennes mobiles (MA20/50), RSI et MACD.
* **Simulateur de Dividendes :** Projection des gains annuels basée sur votre capital investi.

---

## ⚙️ Architecture du Projet

Le système repose sur un pipeline de données robuste et séquencé :

1.  **Collecte (Extraction) :** Scraping multi-sources (Sika Finance & StockAnalysis).
2.  **Traitement (Analyse) :** Calcul des indicateurs de tendance, de momentum et de volatilité.
3.  **Intelligence (Scoring) :** Algorithme de pondération (Rendement, P/E, ROE, RSI).
4.  **Interface (App) :** Visualisation interactive via Streamlit.

---

## 📂 Structure des Fichiers

```text
├── extractor/
│   ├── 01_fetch_data.py        # Scraping & Ingestion des données
│   ├── 02_technical_analysis.py # Calcul des indicateurs techniques
│   ├── 03_scoring.py           # Algorithme de score & signaux
│   └── pipeline.py             # Orchestrateur central du flux
├── app.py                      # Interface utilisateur Streamlit
├── data/                       # Stockage Parquet optimisé (ignoré par Git)
├── requirements.txt            # Liste des dépendances Python
└── .gitignore                  # Protection des fichiers locaux et virtuels
```

# 1. Cloner le dépôt
git clone [https://github.com/kouameruben/brvm-analytics.git](https://github.com/kouameruben/brvm-analytics.git)
cd brvm-analytics

# 2. Installer les dépendances
pip install -r requirements.txt

# 3. Mettre à jour les données (Pipeline)
python extractor/pipeline.py

# 4. Lancer l'application
streamlit run app.py