"""Valide le modèle entraîné avant son enregistrement (gate du Lab 3)."""

import json
from pathlib import Path
from xml.etree import ElementTree

import mlflow
import pandas as pd
import pytest
from mlflow.models import Model

from src.dataset_config import DatasetConfig, load_config
from src.train import MODEL_DIR, TEST_CSV, TRAIN_CSV, compute_metrics

ROOT = Path(__file__).resolve().parents[1]
BEHAVIOR_TESTS = ROOT / "tests" / "test_model_behavior.py"

REPORT_JSON = Path("reports/model_validation.json")
REPORT_MD = Path("reports/model_validation.md")
REPORT_HTML = Path("reports/model_validation.html")
JUNIT_XML = Path("reports/model_behavior.xml")

MAX_TRAIN_TEST_GAP = 0.2

EVIDENTLY_NAMES = {
    "roc_auc": "rocauc",
    "f1": "f1score",
    "precision": "precision",
    "recall": "recall",
    "accuracy": "accuracy",
}

PRESET_METRICS = [
    "accuracy", "precision", "recall", "f1score", "rocauc",
    "logloss", "tpr", "tnr", "fpr", "fnr",
]


def evidently_checks(cfg: DatasetConfig, model, threshold: float) -> list:
    """Rapport Evidently et vérification des métriques."""
    from evidently import BinaryClassification, DataDefinition, Dataset, Report
    from evidently.presets import ClassificationPreset
    from evidently.tests import Reference, eq, gte

    definition = DataDefinition(
        classification=[
            BinaryClassification(
                target="target",
                prediction_probas="proba",
                pos_label=1,
            )
        ]
    )

    def dataset(path: Path) -> Dataset:
        X, y = cfg.read_xy(path)
        frame = pd.DataFrame({
            "target": y.to_numpy(),
            "proba": model.predict_proba(X)[:, 1],
        })
        return Dataset.from_pandas(frame, data_definition=definition)

    tests = {f"{name}_tests": [] for name in PRESET_METRICS}
    tests["rocauc_tests"] = [
        eq(Reference(relative=MAX_TRAIN_TEST_GAP))
    ]

    if cfg.primary_metric in EVIDENTLY_NAMES:
        name = EVIDENTLY_NAMES[cfg.primary_metric]
        tests[f"{name}_tests"].append(
            gte(cfg.promotion_threshold)
        )

    report = Report([
        ClassificationPreset(
            probas_threshold=threshold,
            **tests,
        )
    ])

    snapshot = report.run(
        dataset(TEST_CSV),
        dataset(TRAIN_CSV),
    )

    REPORT_HTML.parent.mkdir(parents=True, exist_ok=True)
    snapshot.save_html(str(REPORT_HTML))

    return [
        {
            "name": test["name"],
            "success": (
                getattr(test["status"], "value", test["status"])
                == "SUCCESS"
            ),
        }
        for test in snapshot.dict()["tests"]
    ]


def behavior_checks() -> list:
    """Lance pytest et récupère les résultats dans un rapport JUnit."""
    JUNIT_XML.parent.mkdir(parents=True, exist_ok=True)

    quiet = [
        "-q",
        "-p", "no:cacheprovider",
        "-W", "ignore::pytest.PytestAssertRewriteWarning",
    ]

    code = pytest.main([
        *quiet,
        str(BEHAVIOR_TESTS),
        f"--junitxml={JUNIT_XML}",
    ])

    if code not in (
        pytest.ExitCode.OK,
        pytest.ExitCode.TESTS_FAILED,
    ):
        return [{
            "name": f"pytest : code retour {int(code)}",
            "success": False,
        }]

    return [
        {
            "name": case.get("name"),
            "success": (
                case.find("failure") is None
                and case.find("error") is None
            ),
            "skipped": case.find("skipped") is not None,
        }
        for case in ElementTree.parse(JUNIT_XML).getroot().iter("testcase")
    ]


def markdown(summary: dict) -> str:
    """Construit le tableau des résultats."""
    lines = [
        f"### Validation du modèle : {summary['n_failed']} échec(s) "
        f"sur {summary['n_checks']}",
        "",
        "| Famille | Test | Statut |",
        "|---|---|---|",
    ]

    for family in ("evidently", "behavior"):
        for check in summary[family]:
            status = (
                "ignoré" if check.get("skipped")
                else ("OK" if check["success"] else "ÉCHEC")
            )
            lines.append(
                f"| {family} | {check['name']} | {status} |"
            )

    return "\n".join(lines) + "\n"


def main() -> int:
    cfg = load_config()

    model = mlflow.sklearn.load_model(str(MODEL_DIR))
    threshold = Model.load(
        str(MODEL_DIR)
    ).metadata["decision_threshold"]

    X, y = cfg.read_xy(TEST_CSV)
    metrics = compute_metrics(
        cfg,
        y,
        model.predict_proba(X)[:, 1],
        threshold,
    )

    evidently = evidently_checks(cfg, model, threshold)
    behavior = behavior_checks()

    failed = [
        check["name"]
        for check in [*evidently, *behavior]
        if not check["success"]
    ]

    summary = {
        "success": not failed,
        "n_checks": len(evidently) + len(behavior),
        "n_failed": len(failed),
        "failed": failed,
        cfg.primary_metric: round(
            float(metrics[cfg.primary_metric]), 4
        ),
        "decision_threshold": round(threshold, 4),
        "evidently": evidently,
        "behavior": behavior,
    }

    REPORT_JSON.parent.mkdir(parents=True, exist_ok=True)
    REPORT_JSON.write_text(
        json.dumps(summary, indent=2, ensure_ascii=False) + "\n",
        encoding="utf-8",
    )
    REPORT_MD.write_text(
        markdown(summary),
        encoding="utf-8",
    )

    print(markdown(summary))
    print(
        "Modèle VALIDÉ"
        if not failed
        else f"Modèle REFUSÉ : {failed}"
    )

    return 0 if not failed else 1


if __name__ == "__main__":
    raise SystemExit(main())