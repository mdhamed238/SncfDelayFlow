import logging
import sys
from pathlib import Path

# Ajouter le dossier scripts au path pour les imports
base_path = Path(__file__).resolve().parent.parent
scripts_path = base_path / "scripts"
sys.path.append(str(scripts_path))

try:
    from clean_data import run_cleaning_pipeline
    from extract_features import extract_features
    from train_model import train_delay_model
    from export_sqlite import export_to_sqlite
except ImportError as e:
    logger = logging.getLogger(__name__)
    logger.error(f"Erreur d'importation des modules : {e}")
    sys.exit(1)

# Configuration du logging global
logging.basicConfig(
    level=logging.INFO,
    format='[%(asctime)s] [%(levelname)s] %(message)s',
    handlers=[
        logging.StreamHandler(sys.stdout)
    ]
)
logger = logging.getLogger(__name__)

def main():
    """Orchestrateur principal du pipeline SNCF DelayFlow."""
    logger.info("Démarrage du pipeline SNCF DelayFlow...")
    
    # Chemins
    data_path = base_path / "data"
    processed_path = data_path / "processed"
    models_path = base_path / "models"
    db_path = data_path / "sncf_data.db"
    
    try:
        # 1. Nettoyage des données (PySpark)
        logger.info("--- Phase 1 : Nettoyage et Ingestion ---")
        run_cleaning_pipeline()
        
        # 2. Features Extraction
        logger.info("--- Phase 2 : Features Extraction ---")
        df_ml = extract_features(processed_path)
        
        # 3. Model Training
        logger.info("--- Phase 3 : Machine Learning ---")
        train_delay_model(df_ml, models_path)
        
        # 4. Export vers SQLite
        logger.info("--- Phase 4 : Exportation des résultats vers SQLite ---")
        export_to_sqlite(processed_path, db_path)
        
        logger.info("Pipeline terminé avec succès !")
        
    except Exception as e:
        logger.error(f"Le pipeline a échoué : {str(e)}", exc_info=True)
        sys.exit(1)

if __name__ == "__main__":
    main()
