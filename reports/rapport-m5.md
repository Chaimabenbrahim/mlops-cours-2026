# Rapport Lab 5 : serving du modèle de fraude avec KServe

## Architecture

Image FastAPI + ONNX Runtime du Lab 4 (modèle version 8), servie par KServe 0.21 en mode Knative, avec la passerelle Kourier sur le port 30080. Ressources par pod : 200m CPU et 256 Mo réservés, 1 CPU et 512 Mo au maximum. Autoscaling KPA sur les requêtes par seconde : cible 10, de 0 à 5 pods.

## Tests de charge

| Run | Requêtes | RPS | P50 (ms) | P95 (ms) | P99 (ms) | Erreurs (%) |
|---|---|---|---|---|---|---|
| run_100 | 19737 | 168.8 | 290 | 970 | 2100 | 0.03 |
| run_500 | 13337 | 74.8 | 2800 | 27000 | 41000 | 31.21 |
| run_1000 | 8819 | 49.7 | 8300 | 61000 | 90000 | 58.79 |

Ces trois tests ont été faits avec 5 pods préchauffés (minReplicas 5), Locust tournant sur la même machine que le cluster.

À froid, le test à 100 utilisateurs donnait 5139 requêtes, 44,2 requêtes/s, un P99 de 13 s et 16,85 % d'erreurs.

## Autoscaling

Le service revient à zéro pod environ 76 secondes après la dernière requête. Le réveil mesuré avec une requête a pris 11,8 secondes. Sous charge, il est monté jusqu'à 5 pods. Avec les ressources par défaut de KServe (1 CPU et 2 Go par pod), seuls 3 pods pouvaient être placés et 2 restaient Pending faute de CPU.

## Canary

La version 2.0.0 ajoute la route /version et sert le même modèle. Sur 200 requêtes, 177 ont été servies par la 1.0.0 et 23 par la 2.0.0 (11,5 % pour une cible de 10 %). La 2.0.0 a ensuite été promue à 100 %.

## Analyse et pistes d'amélioration

La saturation se situe entre 100 et 500 utilisateurs sur cette machine. Sous forte charge, /health répondait trop lentement : la sonde de vivacité a redémarré les pods, ce qui a aggravé les erreurs 502. Pistes : augmenter le délai et le seuil de la sonde de vivacité, garder au moins un pod chaud, ajuster la cible d'autoscaling (10 est très bas, l'énoncé propose 200) et lancer Locust depuis une autre machine. La comparaison avec Triton et BentoML, optionnelle, n'a pas été faite.
