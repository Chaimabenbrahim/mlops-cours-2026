
"""Enregistre et promeut un modèle dans le Model Registry MLflow."""

import argparse
import os

import mlflow
from mlflow import MlflowClient

from src.dataset_config import load_config
from src.train import EXPERIMENT

MODEL_NAME = "scoring-model"

HIGHER_IS_BETTER = {
    "roc_auc",
    "average_precision",
    "f1",
    "precision",
    "recall",
    "accuracy",
}


def parse_args():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--run-id", help="ID du run à enregistrer")
    parser.add_argument("--filter", default="", help="Filtre MLflow")
    return parser.parse_args()


def find_run(client, metric, run_id, extra_filter):
    """Sélectionne le run demandé ou le meilleur run terminé."""
    if run_id:
        return client.get_run(run_id)

    exp = client.get_experiment_by_name(EXPERIMENT)
    if exp is None:
        raise SystemExit(f"Expérience {EXPERIMENT} introuvable")

    filters = ["attributes.status = 'FINISHED'"]
    if extra_filter:
        filters.append(extra_filter)

    runs = client.search_runs(
        [exp.experiment_id],
        filter_string=" and ".join(filters),
        order_by=[
            f"metrics.{metric} DESC",
            "attributes.start_time DESC",
        ],
        max_results=1,
    )

    if not runs or metric not in runs[0].data.metrics:
        raise SystemExit(f"Aucun run trouvé avec la métrique {metric}")

    return runs[0]


def main():
    args = parse_args()
    cfg = load_config()
    metric = cfg.primary_metric
    threshold = cfg.promotion_threshold

    if metric not in HIGHER_IS_BETTER:
        raise SystemExit(f"Métrique non supportée : {metric}")

    mlflow.set_tracking_uri(
        os.getenv("MLFLOW_TRACKING_URI", "http://localhost:5000")
    )
    client = MlflowClient()

    run = find_run(client, metric, args.run_id, args.filter)

    if metric not in run.data.metrics:
        raise SystemExit(f"Le run ne contient pas la métrique {metric}")

    score = run.data.metrics[metric]

    # Éviter de créer plusieurs versions pour le même run.
    existing = client.search_model_versions(
        f"name = '{MODEL_NAME}' and run_id = '{run.info.run_id}'"
    )

    if existing:
        version = existing[0].version
        print(f"Run déjà enregistré : version {version}")
    else:
        model_id = run.outputs.model_outputs[0].model_id
        mv = mlflow.register_model(
            f"models:/{model_id}",
            MODEL_NAME,
        )
        version = mv.version
        print(f"Modèle enregistré : {MODEL_NAME} version {version}")

    passed = score >= threshold

    tags = {
        metric: f"{score:.4f}",
        "validation_status": "passed" if passed else "failed",
        "data_md5": run.data.tags.get("data_md5", "unknown"),
    }

    for key, value in tags.items():
        client.set_model_version_tag(MODEL_NAME, version, key, value)

    # Mettre à jour le Challenger.
    client.set_registered_model_alias(
        MODEL_NAME, "challenger", version
    )
    print(f"@challenger -> version {version} ({metric}={score:.4f})")

    # Promouvoir le modèle uniquement s'il dépasse le seuil
    # et s'il est meilleur que le Champion actuel.
    if not passed:
        print(
            f"Modèle sous le seuil {threshold} : "
            "pas de promotion champion"
        )
    else:
        try:
            current_champion = client.get_model_version_by_alias(
                MODEL_NAME, "champion"
            )
            champion_score = float(
                current_champion.tags.get(metric, "-inf")
            )
        except Exception:
            current_champion = None
            champion_score = float("-inf")

        if score > champion_score:
            client.set_registered_model_alias(
                MODEL_NAME, "champion", version
            )
            print(
                f"@champion -> version {version} "
                f"({metric}={score:.4f})"
            )
        else:
            print(
                f"Champion conservé : version "
                f"{current_champion.version} "
                f"({metric}={champion_score:.4f})"
            )


if __name__ == "__main__":
    main()
