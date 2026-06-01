import pandas as pd
import logging
import joblib
from pathlib import Path
from sklearn.model_selection import train_test_split
from sklearn.ensemble import RandomForestRegressor
from sklearn.compose import ColumnTransformer
from sklearn.preprocessing import OneHotEncoder
from sklearn.pipeline import Pipeline
from sklearn.metrics import mean_absolute_error, mean_squared_error
import numpy as np

logger = logging.getLogger(__name__)

def train_delay_model(df: pd.DataFrame, models_path: Path):
    """
    Entraîne un modèle RandomForest pour prédire les retards.
    """
    logger.info("Entraînement du modèle Machine Learning...")
    
    # Séparation Features / Target
    X = df.drop(columns=["Retard moyen de tous les trains à l'arrivée"])
    y = df["Retard moyen de tous les trains à l'arrivée"]
    
    # Split Train/Test
    X_train, X_test, y_train, y_test = train_test_split(X, y, test_size=0.2, random_state=42)
    
    # Preprocessing : Encodage des gares
    categorical_features = ["Gare de départ", "Gare d'arrivée"]
    numeric_features = ["Annee", "Mois", "Durée moyenne du trajet", "Nombre de circulations prévues"]
    
    preprocessor = ColumnTransformer(
        transformers=[
            ('cat', OneHotEncoder(handle_unknown='ignore'), categorical_features),
            ('num', 'passthrough', numeric_features)
        ]
    )
    
    # Pipeline complet
    model_pipeline = Pipeline(steps=[
        ('preprocessor', preprocessor),
        ('regressor', RandomForestRegressor(n_estimators=100, random_state=42, n_jobs=-1))
    ])
    
    # Entraînement
    model_pipeline.fit(X_train, y_train)
    
    # Évaluation
    y_pred = model_pipeline.predict(X_test)
    mae = mean_absolute_error(y_test, y_pred)
    rmse = np.sqrt(mean_squared_error(y_test, y_pred))
    
    logger.info(f"Modèle entraîné. MAE: {mae:.2f} min, RMSE: {rmse:.2f} min")
    
    # Sauvegarde du modèle
    models_path.mkdir(parents=True, exist_ok=True)
    model_file = models_path / "delay_model.joblib"
    joblib.dump(model_pipeline, model_file)
    
    logger.info(f"Modèle sauvegardé dans : {model_file}")
    
    return model_pipeline

if __name__ == "__main__":
    # Test local rapide si lancé directement
    logging.basicConfig(level=logging.INFO, format='[%(asctime)s] [%(levelname)s] %(message)s')
    # ... (code de test omis pour brièveté, sera testé via le pipeline global)
