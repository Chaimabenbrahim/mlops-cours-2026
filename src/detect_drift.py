
"""Détecte un drift entre des données de référence et des données courantes (Lab 3).

    python -m src.detect_drift [reference.csv courant.csv] [--no-fail]

Pour chaque colonne du dataset :
- KS pour les colonnes numériques ;
- chi2 pour les colonnes catégorielles ;
- PSI pour mesurer l'importance du déplacement ;
- distance de Wasserstein normalisée pour les colonnes numériques.

Une colonne dérive si p-value < ks_alpha ET PSI >= psi_threshold.
Le lot dérive si la proportion de colonnes en drift atteint drift_share.

Sorties : reports/drift.json, reports/drift.md et reports/drift.html.
"""

import argparse
import json
from pathlib import Path

import numpy as np
import pandas as pd
import yaml
from scipy.stats import chi2_contingency, ks_2samp, wasserstein_distance
from evidently import Report
from evidently.presets import DataDriftPreset

from src.dataset_config import load_config

REFERENCE_CSV = Path("data/processed/train.csv")
CURRENT_CSV = Path("data/processed/test.csv")
REPORT_JSON = Path("reports/drift.json")
REPORT_MD = Path("reports/drift.md")
REPORT_HTML = Path("reports/drift.html")
BINS = 10


def psi(ref: pd.Series, cur: pd.Series) -> float:
    """Calcule le Population Stability Index."""
    ref, cur = ref.dropna(), cur.dropna()
    if ref.empty or cur.empty:
        return 0.0

    if pd.api.types.is_numeric_dtype(ref):
        edges = np.unique(np.quantile(ref, np.linspace(0, 1, BINS + 1)))
        if len(edges) < 2:
            return 0.0
        r = np.histogram(ref, bins=edges)[0].astype(float)
        c = np.histogram(cur.clip(edges[0], edges[-1]), bins=edges)[0].astype(float)
    else:
        categories = sorted(set(ref.astype(str)) | set(cur.astype(str)))
        r = ref.astype(str).value_counts().reindex(categories, fill_value=0).to_numpy(float)
        c = cur.astype(str).value_counts().reindex(categories, fill_value=0).to_numpy(float)

    r = r / r.sum()
    c = c / c.sum()
    eps = 1e-6
    r = np.clip(r, eps, None)
    c = np.clip(c, eps, None)
    return float(np.sum((c - r) * np.log(c / r)))


def compare_column(ref: pd.Series, cur: pd.Series) -> dict:
    """Calcule les statistiques de drift pour une colonne."""
    ref, cur = ref.dropna(), cur.dropna()

    if ref.empty or cur.empty:
        return {
            "p_value": 1.0,
            "psi": 0.0,
            "wasserstein": None,
            "drifted": False,
        }

    score_psi = psi(ref, cur)

    if pd.api.types.is_numeric_dtype(ref):
        p_value = float(ks_2samp(ref, cur).pvalue)
        std = float(ref.std())
        distance = float(wasserstein_distance(ref, cur))
        wasserstein = distance / std if std > 0 else 0.0
    else:
        categories = sorted(set(ref.astype(str)) | set(cur.astype(str)))
        observed = pd.crosstab(
            pd.Series(["reference"] * len(ref) + ["current"] * len(cur)),
            pd.Series(list(ref.astype(str)) + list(cur.astype(str))),
        ).reindex(columns=categories, fill_value=0)
        try:
            p_value = float(chi2_contingency(observed).pvalue)
        except ValueError:
            p_value = 1.0
        wasserstein = None

    return {
        "p_value": p_value,
        "psi": score_psi,
        "wasserstein": wasserstein,
    }


def evidently_report(reference: pd.DataFrame, current: pd.DataFrame) -> dict:
    """Construit le rapport Evidently et renvoie son résumé."""
    REPORT_HTML.parent.mkdir(parents=True, exist_ok=True)

    report = Report([DataDriftPreset()])
    result = report.run(
        reference_data=reference,
        current_data=current,
    )
    result.save_html(str(REPORT_HTML))

    try:
        data = result.dict()
    except AttributeError:
        data = result.json()
        if isinstance(data, str):
            data = json.loads(data)

    drifted_columns = []
    try:
        metrics = data.get("metrics", [])
        for metric in metrics:
            value = metric.get("value", {})
            if isinstance(value, dict):
                drifted_columns.extend(value.get("drift_by_columns", {}).keys())
    except (AttributeError, TypeError):
        pass

    return {
        "drifted_columns": sorted(set(drifted_columns)),
        "report": str(REPORT_HTML),
    }


def detect(
    reference: pd.DataFrame,
    current: pd.DataFrame,
    ks_alpha: float,
    psi_threshold: float,
    drift_share: float,
) -> dict:
    """Compare les distributions et applique le seuil du gate."""
    cfg = load_config()
    columns = [c for c in cfg.columns if c in reference.columns and c in current.columns]

    results = {}
    for col in columns:
        stats = compare_column(reference[col], current[col])
        drifted = (
            stats["p_value"] < ks_alpha
            and stats["psi"] >= psi_threshold
        )
        results[col] = {**stats, "drifted": bool(drifted)}

    drifted_columns = [
        name for name, stats in results.items() if stats["drifted"]
    ]
    n_columns = len(results)
    n_drifted = len(drifted_columns)
    share = n_drifted / n_columns if n_columns else 0.0

    evidently = evidently_report(
        reference[columns],
        current[columns],
    )

    return {
        "drift_detected": share >= drift_share,
        "n_columns": n_columns,
        "n_drifted": n_drifted,
        "share_drifted": round(share, 4),
        "drifted_columns": drifted_columns,
        "thresholds": {
            "ks_alpha": ks_alpha,
            "psi_threshold": psi_threshold,
            "drift_share": drift_share,
        },
        "columns": results,
        "evidently": {
            "drifted_columns": len(evidently["drifted_columns"]),
            "report": evidently["report"],
        },
    }


def write_reports(summary: dict) -> None:
    """Écrit les rapports JSON et Markdown."""
    REPORT_JSON.parent.mkdir(parents=True, exist_ok=True)
    REPORT_JSON.write_text(
        json.dumps(summary, indent=2, ensure_ascii=False),
        encoding="utf-8",
    )

    lines = [
        "# Rapport de détection de drift",
        "",
        f"### Drift : {summary['n_drifted']}/{summary['n_columns']} colonnes "
        f"({'DRIFT' if summary['drift_detected'] else 'OK'})",
        "",
        "| Colonne | p-value | PSI | Wasserstein | Drift |",
        "|---|---:|---:|---:|---|",
    ]

    for name, stats in sorted(
        summary["columns"].items(),
        key=lambda item: item[1]["psi"],
        reverse=True,
    ):
        wasserstein = stats["wasserstein"]
        wasserstein_text = (
            f"{wasserstein:.4f}" if wasserstein is not None else "—"
        )
        lines.append(
            f"| {name} | {stats['p_value']:.4f} | "
            f"{stats['psi']:.4f} | {wasserstein_text} | "
            f"{'DRIFT' if stats['drifted'] else 'OK'} |"
        )

    lines.extend([
        "",
        f"Evidently (p-value seule) : "
        f"{summary['evidently']['drifted_columns']} colonne(s)",
        "",
        f"Colonnes en drift : {summary['drifted_columns']}",
        f"Part de colonnes déplacées : {summary['share_drifted']:.0%}",
    ])

    REPORT_MD.write_text("\n".join(lines) + "\n", encoding="utf-8")


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("reference", nargs="?", default=str(REFERENCE_CSV))
    parser.add_argument("current", nargs="?", default=str(CURRENT_CSV))
    parser.add_argument("--ks-alpha", type=float)
    parser.add_argument("--psi-threshold", type=float)
    parser.add_argument("--drift-share", type=float)
    parser.add_argument("--no-fail", action="store_true")
    args = parser.parse_args()

    params = yaml.safe_load(Path("params.yaml").read_text(encoding="utf-8"))
    drift_params = params["drift"]

    ks_alpha = args.ks_alpha if args.ks_alpha is not None else drift_params["ks_alpha"]
    psi_threshold = (
        args.psi_threshold
        if args.psi_threshold is not None
        else drift_params["psi_threshold"]
    )
    drift_share = (
        args.drift_share
        if args.drift_share is not None
        else drift_params["drift_share"]
    )

    reference = pd.read_csv(args.reference)
    current = pd.read_csv(args.current)

    summary = detect(
        reference,
        current,
        ks_alpha,
        psi_threshold,
        drift_share,
    )
    write_reports(summary)

    print(
        f"### Drift : {summary['n_drifted']}/{summary['n_columns']} colonnes "
        f"({'DRIFT' if summary['drift_detected'] else 'OK'})"
    )

    for name, stats in sorted(
        summary["columns"].items(),
        key=lambda item: item[1]["psi"],
        reverse=True,
    ):
        print(
            f"{name:20s} p={stats['p_value']:.4f} "
            f"PSI={stats['psi']:.3f} "
            f"{'DRIFT' if stats['drifted'] else 'OK'}"
        )

    print(
        f"Evidently (p-value seule) : "
        f"{summary['evidently']['drifted_columns']} colonne(s)"
    )

    if summary["drift_detected"]:
        print(
            f"DRIFT DÉTECTÉ : {summary['drifted_columns']} "
            f"({summary['share_drifted']:.0%} des colonnes, "
            f"seuil {drift_share:.0%})"
        )
        return 0 if args.no_fail else 1

    print("Pas de drift détecté.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
