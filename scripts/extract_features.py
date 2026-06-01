import pandas as pd
import logging
from pathlib import Path
from typing import Tuple

logger = logging.getLogger(__name__)

from pyspark.sql import SparkSession

def extract_features(processed_path: Path) -> pd.DataFrame:
    """
    Lit les données nettoyées et génère des features pour le modèle ML.
    """
    logger.info("Extraction des features à partir des données nettoyées...")
    
    # Utilisation de Spark pour lire le parquet (évite la dépendance pyarrow dans pandas)
    spark = SparkSession.builder.getOrCreate()
    
    file_path = processed_path / "liaisons_cleaned"
    if not file_path.exists():
        raise FileNotFoundError(f"Données introuvables : {file_path}")
        
    sdf = spark.read.parquet(str(file_path))
    df = sdf.toPandas()
    
    # 1. Parsing de la date (Format attendu: YYYY-MM)
    df['Date'] = pd.to_datetime(df['Date'], errors='coerce')
    df = df.dropna(subset=['Date'])
    df['Annee'] = df['Date'].dt.year
    df['Mois'] = df['Date'].dt.month
    
    # 2. Sélection des colonnes pertinentes
    features = [
        "Annee", "Mois", "Gare de départ", "Gare d'arrivée", 
        "Durée moyenne du trajet", "Nombre de circulations prévues"
    ]
    target = "Retard moyen de tous les trains à l'arrivée"
    
    # Filtrer les colonnes et supprimer les lignes avec des NaN dans les features/target
    df_ml = df[features + [target]].dropna()
    
    logger.info(f"Features extraites : {df_ml.shape[0]} lignes prêtes pour l'entraînement.")
    
    return df_ml

if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO, format='[%(asctime)s] [%(levelname)s] %(message)s')
    base_path = Path(__file__).resolve().parent.parent
    processed_path = base_path / "data" / "processed"
    try:
        df = extract_features(processed_path)
        print(df.head())
    except Exception as e:
        logger.error(f"Erreur lors de l'extraction : {e}")
