import pandas as pd
import logging
from pathlib import Path
from sqlalchemy import create_engine

logger = logging.getLogger(__name__)

def export_to_sqlite(processed_path: Path, db_path: Path):
    """
    Exporte les fichiers Parquet nettoyés vers une base SQLite locale.
    """
    logger.info(f"Exportation des données vers SQLite : {db_path}...")
    
    # Création du moteur SQLAlchemy
    engine = create_engine(f"sqlite:///{db_path}")
    
    datasets = {
        "liaisons_cleaned": "liaisons",
        "axes_cleaned": "axes",
        "gares_cleaned": "gares"
    }
    
    # Utilisation directe de l'URI pour éviter les problèmes de compatibilité SQLAlchemy/Pandas
    db_uri = f"sqlite:///{db_path}"
    
    for folder_name, table_name in datasets.items():
        data_path = processed_path / folder_name
        if not data_path.exists():
            logger.warning(f"Dossier non trouvé pour l'export : {data_path}")
            continue
            
        logger.info(f"Export de {folder_name} vers la table '{table_name}'...")
        # Lecture du Parquet
        df = pd.read_parquet(data_path)
        
        # Export vers SQL
        df.to_sql(table_name, con=db_uri, if_exists='replace', index=False)
        
    logger.info("Export terminé avec succès.")

if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO, format='[%(asctime)s] [%(levelname)s] %(message)s')
    base_path = Path(__file__).resolve().parent.parent
    processed_path = base_path / "data" / "processed"
    db_path = base_path / "data" / "sncf_data.db"
    export_to_sqlite(processed_path, db_path)
