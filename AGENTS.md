Ce fichier définit le contexte, les objectifs, l'architecture et les règles de codage pour tout Agent IA (Cursor, Windsurf, Copilot, Gemini) travaillant sur le projet **SNCF DelayFlow**. Lisez attentivement ce document avant de générer ou de modifier du code.

---

## 🎯 1. Vision du Projet
**SNCF DelayFlow** est un POC (Proof of Concept) de pipeline d'ingestion et d'analyse de données de retards ferroviaires, conçu pour s'exécuter à 100% en local de manière gratuite. L'objectif est de démontrer une maîtrise technique avancée (PySpark, architecture de pipeline, ML léger, Dashboard interactif) dans un format compact et optimisé pour une démo live de moins de 10 minutes.

---

## 🛠️ 2. Stack Technique Restreinte
L'agent doit impérativement se limiter aux technologies suivantes. Aucune dépendance cloud payante (AWS, GCP) ou infrastructure lourde externe (Kafka, cluster Spark distant) ne doit être introduite.

- **Langage** : Python 3.10+
- **Traitement de Données** : PySpark (Mode local : `SparkSession.builder.master("local[*]")`)
- **Stockage Intermédiaire & KPIs** : SQLite (via le module natif `sqlite3` de Python)
- **Machine Learning** : Scikit-learn (Random Forest ou Régression Linéaire pour la prédiction)
- **Visualisation & UI** : Streamlit (Composants natifs et Plotly pour les graphiques)
- **Conteneurisation** : Docker / Docker-compose (pour isoler l'application complète)

---

## 📂 3. Structure de Fichiers Cible
L'agent doit respecter scrupuleusement la structure de répertoires suivante lors de la création de nouveaux fichiers :
```plaintext
sncf-delayflow/
├── data/
│   ├── raw/                 # Fichiers sources bruts (CSV/JSON)
│   └── processed/           # Base SQLite de production locale
├── scripts/
│   ├── __init__.py
│   ├── generate_sample_data.py # Générateur de données de simulation
│   ├── extract_data.py      # Simulation d'ingestion (API / Fichiers)
│   ├── clean_data.py        # Pipeline de nettoyage PySpark
│   ├── aggregate_metrics.py # Calcul des KPIs et persistance SQLite
│   ├── train_model.py       # Entraînement du modèle Scikit-learn
│   └── run_pipeline.py      # Orchestrateur / Point d'entrée principal
├── app/
│   └── dashboard.py         # Application Streamlit
├── AGENTS.md                # Ce fichier
├── Dockerfile
├── docker-compose.yml
└── requirements.txt
```

## ⚙️ 4. Règles de Développement & Contraintes Édictées pour l'IA

### 4.1 PySpark Local Mode
- Toujours initialiser la session Spark avec une configuration mémoire explicite et adaptative, par exemple : `.config("spark.driver.memory", "2g")`.
- Fermer systématiquement la session Spark à la fin de chaque script de traitement via `spark.stop()`.
- Privilégier les fonctions natives de `pyspark.sql.functions` plutôt que les UDFs Python pour garantir les performances.

### 4.2 Traitement des Anomalies Métiers (Règles de Nettoyage)
- **Retards négatifs** : Les retards négatifs (train en avance) doivent être ramenés à 0 minute de retard : `when(col("retard") < 0, 0).otherwise(col("retard"))`.
- **Valeurs manquantes** : Filtrer et journaliser les lignes sans `train_id` ou sans gare. Remplacer les causes de retard manquantes par `"Inconnue"`.

### 4.3 Gestion du Stockage SQLite
- L’écriture dans SQLite depuis PySpark doit se faire en convertissant le DataFrame Spark final en DataFrame Pandas (`.toPandas()`), puis en utilisant `to_sql()` de SQLAlchemy ou l’API native `sqlite3`.
- Les tables SQLite doivent être indexées sur les colonnes fréquemment requêtées (ex : `ligne`, `gare_depart`).

### 4.4 Style de Code et Robustesse
- **Journalisation** : Utiliser le module `logging` de Python avec un format standard : `[%(asctime)s] [%(levelname)s] %(message)s`. Ne pas utiliser de `print()`.
- **Gestion des erreurs** : Envelopper les blocs critiques (connexion DB, transformations Spark, prédictions ML) dans des structures `try...except` explicites avec capture des traces d’erreurs.

---

## 🎯 5. Objectifs de Performance (KPI de Démo)
- Temps d’exécution total du pipeline complet (`run_pipeline.py`) : **< 30 secondes** sur un jeu de données de 10 000 lignes.
- Temps de réponse et rafraîchissement des graphiques Streamlit : **< 1 seconde**.