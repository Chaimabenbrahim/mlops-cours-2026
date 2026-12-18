"""Enregistrement et promotion des modèles dans le MLflow Model Registry."""

import os

import mlflow
import yaml
from mlflow import MlflowClient

EXPERIMENT_NAME = "scoring"
MODEL_NAME = "scoring-model"

RUN_IDS = [
    "5fff360f85eb4d48ba74d247128a3b4e",
    "d885c7736f7c4e68999fb49ea4232706",
    "7223c35b06064deda13371c6f4af3376",
]


def main() -> None:
    tracking_uri = os.getenv(
        "MLFLOW_TRACKING_URI", "http://localhost:5000"
    )
    mlflow.set_tracking_uri(tracking_uri)
    client = MlflowClient(tracking_uri=tracking_uri)

    with open("dataset.yaml", encoding="utf-8") as file:
        dataset_cfg = yaml.safe_load(file)

    threshold = float(
        dataset_cfg["metrics"]["promotion_threshold"]
    )

    experiment = mlflow.get_experiment_by_name(EXPERIMENT_NAME)
    if experiment is None:
        raise RuntimeError(
            f"Expérience introuvable : {EXPERIMENT_NAME}"
        )

    candidates = []

    for run_id in RUN_IDS:
        run = client.get_run(run_id)

        if run.info.experiment_id != experiment.experiment_id:
            raise ValueError(f"Run hors expérience scoring : {run_id}")

        if run.info.status != "FINISHED":
            raise ValueError(f"Run non terminé : {run_id}")

        model_outputs = run.outputs.model_outputs
        if not model_outputs:
            raise ValueError(f"Aucun modèle enregistré pour {run_id}")

        model_id = model_outputs[0].model_id
        roc_auc = float(run.data.metrics["roc_auc"])

        version = mlflow.register_model(
            model_uri=f"models:/{model_id}",
            name=MODEL_NAME,
            tags={
                "source_run_id": run_id,
                "model_type": run.data.tags.get("model_type", "unknown"),
            },
        )

        candidates.append(
            {
                "version": version.version,
                "run_id": run_id,
                "roc_auc": roc_auc,
            }
        )

        print(
            f"Version {version.version} créée : "
            f"ROC AUC={roc_auc:.3f}, run={run_id}"
        )

    candidates.sort(
        key=lambda item: item["roc_auc"],
        reverse=True,
    )

    challenger = candidates[1]
    client.set_registered_model_alias(
        MODEL_NAME,
        "challenger",
        challenger["version"],
    )
    print(
        f"Alias challenger -> version {challenger['version']}"
    )

    champion = candidates[0]
    if champion["roc_auc"] >= threshold:
        client.set_registered_model_alias(
            MODEL_NAME,
            "champion",
            champion["version"],
        )
        print(
            f"Alias champion -> version {champion['version']} "
            f"(ROC AUC={champion['roc_auc']:.3f})"
        )
    else:
        print(
            f"Aucun champion : ROC AUC={champion['roc_auc']:.3f} "
            f"< seuil={threshold:.3f}"
        )

    print(f"\nModèle enregistré : {MODEL_NAME}")
    print(f"Nombre de versions créées : {len(candidates)}")


if __name__ == "__main__":
    main()
