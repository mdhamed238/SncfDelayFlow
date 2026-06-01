import logging
from pathlib import Path
from typing import Optional
from pyspark.sql import SparkSession, DataFrame
from pyspark.sql import functions as F

# Configuration du logging
logger = logging.getLogger(__name__)

def get_spark_session(app_name: str = "SNCF_DelayFlow_Cleaning") -> SparkSession:
    """Initialise et retourne une SparkSession locale."""
    return (
        SparkSession.builder
        .appName(app_name)
        .config("spark.driver.host", "localhost")
        .master("local[*]")
        .getOrCreate()
    )

def clean_regularite_liaisons(df: DataFrame) -> DataFrame:
    """Nettoie les données de régularité par liaisons."""
    logger.info("Nettoyage des données de régularité par liaisons...")
    # Remplacer les valeurs manquantes dans les colonnes critiques de retard par 0
    delay_cols = [
        "Retard moyen des trains en retard au départ",
        "Retard moyen de tous les trains au départ",
        "Retard moyen des trains en retard à l'arrivée",
        "Retard moyen de tous les trains à l'arrivée"
    ]
    
    for col in delay_cols:
        if col in df.columns:
            # S'assurer que les colonnes sont bien au format numérique
            df = df.withColumn(col, F.col(col).cast("double"))
            df = df.fillna({col: 0.0})
            
    # Supprimer les lignes où Date est nulle ou ne ressemble pas à une date (YYYY-MM)
    # Le dataset SNCF contient parfois des commentaires sur plusieurs lignes qui polluent la colonne Date
    df = df.filter(F.col("Date").rlike(r"^\d{4}-\d{2}$"))
    
    return df

def clean_gares(df: DataFrame) -> DataFrame:
    """Nettoie le référentiel des gares."""
    logger.info("Nettoyage du référentiel des gares...")
    # Sélectionner les colonnes essentielles et renommer pour plus de clarté
    cols_to_keep = {
        "Nom_Gare": "nom_gare",
        "Trigramme": "code_gare",
        "Position géographique": "coordonnees",
        "Code commune": "code_commune"
    }
    
    df = df.select([F.col(c).alias(new_c) for c, new_c in cols_to_keep.items() if c in df.columns])
    
    # Extraire Lat/Lon de la colonne 'coordonnees' (format "lat, lon")
    if "coordonnees" in df.columns:
        split_col = F.split(F.col("coordonnees"), ", ")
        df = df.withColumn("latitude", split_col.getItem(0).cast("double"))
        df = df.withColumn("longitude", split_col.getItem(1).cast("double"))
        
    return df

def run_cleaning_pipeline():
    """Exécute le pipeline de nettoyage complet."""
    spark = get_spark_session()
    
    # Chemins via pathlib
    base_path = Path(__file__).resolve().parent.parent
    raw_path = base_path / "data" / "raw"
    processed_path = base_path / "data" / "processed"
    
    processed_path.mkdir(parents=True, exist_ok=True)
    
    datasets = {
        "regularite-mensuelle-tgv-par-liaisons.csv": ("liaisons_cleaned", clean_regularite_liaisons),
        "regularite-mensuelle-tgv-par-axe.csv": ("axes_cleaned", lambda df: df), 
        "gares-de-voyageurs.csv": ("gares_cleaned", clean_gares)
    }
    
    for file_name, (out_name, clean_func) in datasets.items():
        file_path = raw_path / file_name
        if not file_path.exists():
            logger.warning(f"Fichier non trouvé : {file_path}")
            continue
            
        logger.info(f"Traitement de {file_name}...")
        
        # Lecture avec gestion du séparateur ';'
        df = spark.read.option("header", "true").option("sep", ";").option("inferSchema", "true").csv(str(file_path))
        
        # Application du nettoyage
        df_cleaned = clean_func(df)
        
        # Sauvegarde en Parquet
        output_file = processed_path / out_name
        df_cleaned.write.mode("overwrite").parquet(str(output_file))
        logger.info(f"Sauvegardé : {output_file}")

    spark.stop()

if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO, format='[%(asctime)s] [%(levelname)s] %(message)s')
    run_cleaning_pipeline()
