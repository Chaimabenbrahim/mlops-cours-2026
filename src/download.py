
"""Télécharge le dataset Fraud Detection depuis Hugging Face."""

from __future__ import annotations

from pathlib import Path

import pandas as pd
from huggingface_hub import hf_hub_download

from src.dataset_config import load_config


REPO_ID = "Nachammai41/fraud-detection-underserved-20k"
FILENAME = "fraud_detection_20k.parquet"


def main() -> int:
    cfg = load_config()

    print("Téléchargement du dataset depuis Hugging Face...")

    parquet_path = hf_hub_download(
        repo_id=REPO_ID,
        filename=FILENAME,
        repo_type="dataset",
    )

    df = pd.read_parquet(parquet_path)

    # Conversion explicite des variables numériques
    for col in cfg.numeric:
        df[col] = pd.to_numeric(df[col], errors="raise")

    # Vérification des colonnes définies dans dataset.yaml
    cfg.validate_columns(df)

    # Export au format CSV attendu par le pipeline MLOps
    out = Path(cfg.raw_path)
    out.parent.mkdir(parents=True, exist_ok=True)

    df[cfg.columns].to_csv(out, index=False)

    share = (df[cfg.target] == cfg.positive_class).mean()

    print(f"{len(df)} lignes téléchargées depuis Hugging Face.")
    print(f"Fichier enregistré : {out}")
    print(f"Part des fraudes : {share:.2%}")

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
