
"""Évaluation du modèle entraîné sur le jeu de test."""
import json
from pathlib import Path

import mlflow
import mlflow.sklearn
from mlflow.models import Model

from src.dataset_config import load_config
from src.train import compute_metrics

MODEL_DIR = Path("models/model")
TEST_CSV = Path("data/processed/test.csv")
REPORT = Path("reports/metrics.json")


def main() -> None:
    cfg = load_config()

    # Charger le modèle local et son seuil de décision.
    model = mlflow.sklearn.load_model(str(MODEL_DIR))
    metadata = Model.load(str(MODEL_DIR)).metadata or {}
    threshold = float(metadata["decision_threshold"])

    # Charger les données de test.
    X_test, y_test = cfg.read_xy(TEST_CSV)

    # Calculer les probabilités et les métriques.
    probabilities = model.predict_proba(X_test)[:, 1]
    metrics = compute_metrics(cfg, y_test, probabilities, threshold)

    # Ajouter les informations de traçabilité.
    report = {
        "model_run_id": metadata.get("mlflow_run_id"),
        "decision_threshold": threshold,
        "primary_metric": cfg.primary_metric,
        **metrics,
    }

    REPORT.parent.mkdir(parents=True, exist_ok=True)
    REPORT.write_text(
        json.dumps(report, indent=2, ensure_ascii=False),
        encoding="utf-8",
    )

    print(f"Évaluation terminée : {REPORT}")
    print(json.dumps(report, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
