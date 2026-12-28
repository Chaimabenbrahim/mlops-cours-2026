
"""Exécute une étape du projet (python -m src.<étape>) pour un orchestrateur.

Une étape = une stage de dvc.yaml : des entrées (deps), une commande, des sorties (outs).
Elle tourne dans un dossier de travail temporaire qui reproduit l'arborescence du projet.
"""

from __future__ import annotations

import argparse
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OUTPUT_DIRS = ("data", "models", "reports")
XCOM_FILE = Path("/airflow/xcom/return.json")


def copy(src: str | Path, dst: str | Path) -> None:
    """Copie un fichier ou un dossier, en créant les dossiers parents."""
    src, dst = Path(src), Path(dst)
    dst.parent.mkdir(parents=True, exist_ok=True)
    if src.is_dir():
        shutil.copytree(src, dst, dirs_exist_ok=True)
    else:
        shutil.copyfile(src, dst)


def execute(module: str, args, workdir: Path, env: dict | None = None) -> None:
    """Lance python -m <module> dans le dossier de travail."""
    shutil.copyfile(ROOT / "params.yaml", workdir / "params.yaml")
    run_env = {**os.environ, **(env or {})}
    run_env["PYTHONPATH"] = os.pathsep.join(
        filter(None, [str(ROOT), os.getenv("PYTHONPATH")])
    )
    config = Path(os.getenv("DATASET_CONFIG", ROOT / "dataset.yaml")).resolve()
    run_env["DATASET_CONFIG"] = str(config)
    cmd = [sys.executable, "-m", module, *map(str, args)]
    print("+", " ".join(cmd), flush=True)
    subprocess.run(cmd, cwd=workdir, env=run_env, check=True)


def run_stage(module: str, args=(), inputs=None, outputs=None, env=None) -> None:
    """Copie les entrées, exécute l'étape, puis copie les sorties."""
    with tempfile.TemporaryDirectory(prefix="stage-") as tmp:
        work = Path(tmp)
        copy(ROOT / "dataset.yaml", work / "dataset.yaml")

        # Copier le code source et la suite Great Expectations.
        for name in ("src", "gx", "tests"):
            copy(ROOT / name, work / name)

        for name in ("params.yaml",):
            copy(ROOT / name, work / name)

        for dst, src in (inputs or {}).items():
            copy(src, work / dst)

        # Copier les sorties même si l'étape échoue,
        # afin de conserver les rapports de validation.
        try:
            execute(module, args, work, env)
        finally:
            for src, dst in (outputs or {}).items():
                source = work / src
                if source.exists():
                    copy(source, dst)

        print(f"Étape {module} terminée.", flush=True)


def _s3(workspace: str):
    """Prépare un client S3 pour un workspace Airflow."""
    import boto3

    match = re.match(r"s3://([^/]+)/?(.*)", workspace)
    if not match:
        raise ValueError(f"Workspace S3 invalide : {workspace}")
    bucket, prefix = match.groups()
    s3 = boto3.client(
        "s3",
        endpoint_url=os.getenv("AWS_ENDPOINT_URL"),
        region_name=os.getenv("AWS_DEFAULT_REGION", "us-east-1"),
    )
    try:
        s3.head_bucket(Bucket=bucket)
    except Exception:
        s3.create_bucket(Bucket=bucket)
    return s3, bucket, prefix.strip("/")


def pull(workspace: str, work: Path) -> None:
    """Récupère l'arborescence du run depuis S3 ou un dossier local."""
    if workspace.startswith("s3://"):
        s3, bucket, prefix = _s3(workspace)
        paginator = s3.get_paginator("list_objects_v2")
        for page in paginator.paginate(Bucket=bucket, Prefix=prefix):
            for item in page.get("Contents", []):
                key = item["Key"]
                relative = key[len(prefix):].lstrip("/")
                if relative:
                    dst = work / relative
                    dst.parent.mkdir(parents=True, exist_ok=True)
                    s3.download_file(bucket, key, str(dst))
    else:
        src = Path(workspace)
        if src.exists():
            copy(src, work)


def snapshot(work: Path) -> dict[Path, int]:
    """Fichiers de sortie présents et leur date de modification."""
    return {
        p: p.stat().st_mtime_ns
        for d in OUTPUT_DIRS
        for p in (work / d).rglob("*")
        if p.is_file()
    }


def push(work: Path, workspace: str, before: dict[Path, int]) -> None:
    """Publie les fichiers créés ou modifiés par l'étape."""
    changed = [
        p for p, mtime in snapshot(work).items()
        if before.get(p) != mtime
    ]
    if workspace.startswith("s3://"):
        s3, bucket, prefix = _s3(workspace)
        for p in changed:
            s3.upload_file(
                str(p), bucket,
                f"{prefix}/{p.relative_to(work).as_posix()}"
            )
    else:
        for p in changed:
            copy(p, Path(workspace) / p.relative_to(work))
    print(f"{len(changed)} fichier(s) publié(s) dans {workspace}", flush=True)


def xcom_summary(work: Path) -> dict:
    """Petites valeurs pour les tasks suivantes : run MLflow et métriques."""
    from mlflow.models import Model

    from src.evaluate import METRICS_JSON
    from src.train import MODEL_DIR

    summary = {}
    if (work / MODEL_DIR / "MLmodel").exists():
        summary["mlflow_run_id"] = Model.load(
            work / MODEL_DIR
        ).metadata["mlflow_run_id"]
    if (work / METRICS_JSON).exists():
        summary["metrics"] = json.loads(
            (work / METRICS_JSON).read_text()
        )
    return summary


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Exécute une étape du projet (task Airflow)",
        allow_abbrev=False,
    )
    parser.add_argument("module", help="étape à lancer, ex. src.prepare")
    parser.add_argument(
        "--workspace", required=True,
        help="s3://bucket/préfixe ou dossier",
    )
    parser.add_argument(
        "--xcom", action="store_true",
        help=f"résumé écrit dans {XCOM_FILE}",
    )
    opts, args = parser.parse_known_args()
    args = [a for a in args if a != "--"]

    with tempfile.TemporaryDirectory(prefix="stage-") as tmp:
        work = Path(tmp)
        pull(opts.workspace, work)
        before = snapshot(work)
        execute(opts.module, args, work)
        push(work, opts.workspace, before)
        if opts.xcom:
            summary = xcom_summary(work)
            XCOM_FILE.parent.mkdir(parents=True, exist_ok=True)
            XCOM_FILE.write_text(
                json.dumps(summary), encoding="utf-8"
            )
            print("XCom :", summary, flush=True)


if __name__ == "__main__":
    main()
