# Rapport Lab 4 : packaging du modèle de détection de fraude

Modèle : scoring-model version 8 (gradient boosting, ROC AUC 0,941), seuil de décision 0,167.

## Comparatif des tailles

| Image | Sur le disque | Compressée | CVE HIGH | CVE CRITICAL | Total |
|---|---|---|---|---|---|
| naive | 2,88 Go | 911 Mo | 450 | 7 | 457 |
| bentoml | 1,42 Go | 360 Mo | 208 | 4 | 212 |
| optimized | 536 Mo | 125 Mo | 53 | 0 | 53 |

## Comparatif des latences

| Backend | P50 (ms) | P95 (ms) | P99 (ms) |
|---|---|---|---|
| scikit-learn, 1 ligne | 6,699 | 10,476 | 13,989 |
| ONNX Runtime, 1 ligne | 0,120 | 0,239 | 0,481 |
| ONNX Runtime, lot de 100 | 0,582 | 0,884 | 1,252 |

## Interprétation

L'image optimisée est plus petite car elle part de python:3.12-slim, utilise un build multi-stage et ne copie que les fichiers utiles au service. Elle n'embarque ni MLflow ni scikit-learn. L'image naïve copie tout le dépôt, y compris potentiellement le fichier .env et ses identifiants, et tourne en root : elle ne doit jamais être publiée.

ONNX est environ 56 fois plus rapide en médiane pour une ligne, car il évite le surcoût de pandas et du pipeline scikit-learn. La vérification sur 4 000 lignes donne les mêmes décisions dans 100 % des cas.

Trivy trouve beaucoup moins de vulnérabilités dans l'image optimisée, mais il en reste 53 de niveau HIGH. ModelScan n'analyse pas le format ONNX : celui-ci est plus sûr car il décrit un graphe sans code Python. En revanche, ModelScan détecte l'appel system caché dans le pickle piégé.

## Choix recommandé

Nous recommandons l'image optimisée avec FastAPI et ONNX Runtime : la plus petite, sans vulnérabilité CRITICAL détectée, avec un utilisateur non administrateur (UID 10001) et un contrôle de santé. BentoML simplifie le packaging mais produit ici une image plus lourde et utilise un modèle sérialisé en pickle.

## Pistes d'amélioration

Mettre à jour régulièrement l'image de base et les dépendances, puis relancer Trivy. Évaluer une image distroless pour réduire la surface d'attaque. Effectuer un test de charge avec Locust. Étudier la quantification seulement si la latence devient un problème, en vérifiant que les décisions restent identiques.
