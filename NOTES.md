# Lab 1 — Reproductibilité MLOps

## 1. Prérequis
- Python 3.12
- uv
- Docker Desktop
- kind et kubectl
- Accès au dépôt Git et au stockage distant DVC

## 2. Installer les dépendances
uv sync

## 3. Récupérer les données avec DVC
uv run dvc pull

## 4. Reproduire le pipeline
uv run dvc repro

Le pipeline exécute download, prepare, train et evaluate.
Les métriques sont générées dans reports/metrics.json.

## 5. MLflow
Interface : http://127.0.0.1:5000
Expérience : scoring
Registre : scoring-model
Alias : champion et challenger

Promotion du modèle :
uv run python -m src.promote

## 6. Feast
uv run feast -c features apply

uv run feast -c features materialize 2026-01-01T00:00:00+00:00 2026-01-02T00:00:00+00:00

## 7. Vérification finale
make check-m1
