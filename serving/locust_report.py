import csv
from pathlib import Path

RUNS = ["100", "500", "1000"]
REPORT_DIR = Path("reports/m5")


def read_stats(run):
    file_path = REPORT_DIR / f"run_{run}_pf_stats.csv"

    with open(file_path, newline="", encoding="utf-8") as file:
        rows = list(csv.DictReader(file))

    for row in rows:
        if row.get("Name") == "Aggregated":
            return row

    raise ValueError(f"Ligne Aggregated introuvable dans {file_path}")


def main():
    results = []

    for run in RUNS:
        stats = read_stats(run)

        requests = int(stats["Request Count"])
        failures = int(stats["Failure Count"])
        errors = failures / requests * 100 if requests else 0

        results.append(
            {
                "run": f"run_{run}",
                "requests": requests,
                "rps": float(stats["Requests/s"]),
                "p50": float(stats["50%"]),
                "p95": float(stats["95%"]),
                "p99": float(stats["99%"]),
                "errors": errors,
            }
        )

    print("\n## Benchmark de latence\n")
    print("| Run | Requêtes | RPS | P50 (ms) | P95 (ms) | P99 (ms) | Erreurs (%) |")
    print("|---|---:|---:|---:|---:|---:|---:|")

    for r in results:
        print(
            f"| {r['run']} | {r['requests']} | {r['rps']:.2f} | "
            f"{r['p50']:.0f} | {r['p95']:.0f} | {r['p99']:.0f} | "
            f"{r['errors']:.4f} |"
        )

    output = REPORT_DIR / "rapport_charge.csv"
    with open(output, "w", newline="", encoding="utf-8") as file:
        fields = ["Run", "Requetes", "RPS", "P50_ms", "P95_ms", "P99_ms", "Erreurs_pct"]
        writer = csv.DictWriter(file, fieldnames=fields)
        writer.writeheader()

        for r in results:
            writer.writerow(
                {
                    "Run": r["run"],
                    "Requetes": r["requests"],
                    "RPS": round(r["rps"], 2),
                    "P50_ms": r["p50"],
                    "P95_ms": r["p95"],
                    "P99_ms": r["p99"],
                    "Erreurs_pct": round(r["errors"], 4),
                }
            )

    print(f"\nRapport CSV généré : {output}")


if __name__ == "__main__":
    main()
