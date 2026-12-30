# Rapport — Lab 5 : serving avec KServe

Binôme : Non renseigné · Dataset : fraud-detection-20k · Modèle : `scoring-model` v8 ·
Seuil de décision servi : 0.1667

## 1. Résumé

Le modèle de détection de fraude est déployé avec KServe dans un InferenceService nommé `scoring-model`, en mode Knative, avec FastAPI et ONNX Runtime. La passerelle utilisée est Kourier. L'autoscaling Knative est configuré avec une métrique RPS, un maximum de 5 réplicas et le scale-to-zero. À la fin du Lab, la version API 2.0.0 est promue à 100 % du trafic.

## 2. Benchmark de latence

Les tests Locust ont été réalisés sur le endpoint `/predict` avec 100, 500 et 1000 utilisateurs. Les résultats ci-dessous proviennent des exécutions réussies avec port-forward.

| Run | Requêtes | RPS | P50 (ms) | P95 (ms) | P99 (ms) | Erreurs (%) |
|---|---:|---:|---:|---:|---:|---:|
| run_100 | 7499 | 64.74 | 1200 | 1900 | 6900 | 0.0133 |
| run_500 | 11486 | 64.60 | 7100 | 14000 | 29000 | 0.1828 |
| run_1000 | 9026 | 52.55 | 11000 | 57000 | 97000 | 0.1219 |

Point de saturation : la dégradation de latence est visible dès 500 utilisateurs. Le débit reste proche de 64.7 RPS entre 100 et 500 utilisateurs, puis diminue à 52.55 RPS à 1000 utilisateurs. Le P99 atteint 97 000 ms à cette dernière charge.

## 3. Scale-up observé

| Run | Pods (max observé) | CPU moyen par pod | Temps pour atteindre ce nombre de pods |
|---|---|---|---|
| run_100 | Non mesuré | Non mesuré | Non mesuré |
| run_500 | Non mesuré | Non mesuré | Non mesuré |
| run_1000 | Non mesuré | Non mesuré | Non mesuré |

Scale-to-zero : le scale-to-zero a été vérifié, mais le délai exact n'a pas été mesuré. Démarrage à froid (`curl -w`) : non mesuré. La commande `kubectl top pods` n'a pas fourni de métriques CPU, car l'API Metrics n'était pas disponible.

## 4. Analyse canary

- Répartition configurée pendant le test Canary : 90 % pour la version 1.0.0 et 10 % pour la version 2.0.0.
- Répartition observée sur 200 requêtes : non mesurée avec un comptage `/metadata` exploitable.
- Le split configuré est cohérent avec la cible 90/10, mais la répartition réelle sur 200 requêtes n'a pas été confirmée statistiquement.
- Décision : promotion de la version 2.0.0 à 100 % du trafic. Après promotion, 20 requêtes sur 20 vers `/version` ont retourné la version API 2.0.0.

## 5. Points d'amélioration

- Rendre Metrics Server opérationnel pour mesurer la consommation CPU et mémoire des pods.
- Collecter les métriques de scale-up pendant les tests Locust afin de mesurer le nombre maximal de pods et le temps de réaction.
- Mesurer précisément le délai de scale-to-zero et le démarrage à froid.
- Réaliser un comptage de 200 requêtes sur `/metadata` pendant le Canary pour mesurer la répartition réelle entre les deux versions.
- Étudier l'augmentation des ressources CPU et mémoire, ainsi que l'ajustement de la cible RPS, afin de réduire la latence sous forte charge.
- Étudier le batching pour améliorer le débit de prédictions.

## 6. (Optionnel) Comparatif des serveurs et bonus batch

Les comparaisons BentoML et Triton n'ont pas été réalisées dans ce Lab.

| Serveur | Protocole | P50 (ms) | P95 (ms) | P99 (ms) | Image | Mémoire du pod |
|---|---|---|---|---|---|---|
| FastAPI + ONNX Runtime (`scoring-model`) | V1 `/predict` | 1200 | 1900 | 6900 | `scoring-api:1.0.0` | Non mesurée |
| BentoML + scikit-learn (`scoring-bento`) | V1 `/predict` | Non mesuré | Non mesuré | Non mesuré | Non déployée | Non mesurée |
| Triton + ONNX Runtime (`scoring-triton`) | V2 | Non mesuré | Non mesuré | Non mesuré | Non déployée | Non mesurée |

Bonus batch (`BATCH_SIZE=50`) : non réalisé. Le débit en batch n'a donc pas été mesuré.
