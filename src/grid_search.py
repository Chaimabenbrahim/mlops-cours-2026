
"""Lance 22 runs d'entraînement dans l'expérience MLflow « scoring »."""

import os
import subprocess
import sys
from itertools import product

CONFIGS = [
    # Modèle de référence : Dummy
    ("dummy", []),

    # Logistic Regression : 4 valeurs de C × 2 class_weight = 8 runs
    *[
        ("logistic_regression", ["--C", str(c), "--class_weight", w])
        for c, w in product(
            [0.01, 0.1, 1.0, 10.0],
            ["none", "balanced"],
        )
    ],

    # Random Forest : 3 valeurs de n_estimators × 3 profondeurs = 9 runs
    *[
        ("random_forest", ["--n_estimators", str(n), "--max_depth", str(d)])
        for n, d in product(
            [100, 200, 400],
            [4, 8, "none"],
        )
    ],

    # Gradient Boosting : 2 valeurs de n_estimators × 2 profondeurs = 4 runs
    *[
        ("gradient_boosting", ["--n_estimators", str(n), "--max_depth", str(d)])
        for n, d in product(
            [100, 200],
            [2, 3],
        )
    ],
]


def main() -> None:
    print(f"Lancement de {len(CONFIGS)} runs...")

    # Identifie les runs lancés par le grid search dans MLflow
    env = {**os.environ, "LAUNCHED_BY": "grid_search"}

    for i, (model, args) in enumerate(CONFIGS, 1):
        # Utilise le Python de l'environnement courant
        cmd = [
            sys.executable,
            "-m",
            "src.train",
            "--model",
            model,
            *args,
        ]

        print(
            f"[{i}/{len(CONFIGS)}] {' '.join(cmd[1:])}",
            flush=True,
        )

        # Lance un entraînement et attend sa fin avant le suivant
        subprocess.run(cmd, check=True, env=env)

    print("✓ Tous les runs sont terminés.")


if __name__ == "__main__":
    main()
