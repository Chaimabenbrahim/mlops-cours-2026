# Rapport — Lab 4 : packaging du modèle

**Binôme :** TODO  
**Dataset :** `fraud-detection-20k`  
**Modèle :** `scoring-model` — Version 8

## 1. Comparatif des tailles

| Image | Taille (CONTENT SIZE) | CVE HIGH | CVE CRITICAL | Total |
|---|---:|---:|---:|---:|
| `scoring-api:naive` | 594 MB | 452 | 6 | 458 |
| `scoring-api:optimized` | 125 MB | 53 | 0 | 53 |
| `scoring-api:bentoml` | 360 MB | 210 | 3 | 213 |

L'image optimisée est la plus légère. Elle réduit également fortement le nombre de vulnérabilités détectées par Trivy.

## 2. Comparatif des latences

Benchmark réalisé avec 1000 appels par backend après 10 appels de chauffe.

| Backend | P50 (ms) | P95 (ms) | P99 (ms) |
|---|---:|---:|---:|
| sklearn_pipeline | 8.931 | 10.519 | 11.668 |
| onnx_python | 0.111 | 0.153 | 0.676 |
| onnx_batch_100 | 0.551 | 1.290 | 3.266 |

Accélération ONNX par rapport à Scikit-learn (P50, une ligne) : **x80.3**.

## 3. Interprétation

- **Taille de l'image optimisée :** elle utilise une image Python slim et une construction Docker multi-stage. Seules les dépendances nécessaires à l'exécution sont conservées.
- **Performance ONNX :** ONNX réduit le surcoût d'exécution par rapport au pipeline Scikit-learn. Le benchmark montre une accélération P50 de x80.3 pour une ligne.
- **Trivy :** l'image naive présente 458 vulnérabilités HIGH et CRITICAL, contre 53 pour l'image optimisée et 213 pour BentoML. L'image optimisée ne présente aucune vulnérabilité CRITICAL dans ce scan.
- **ModelScan :** le fichier ONNX est ignoré (« Model Scan did not scan file »). En revanche, ModelScan détecte dans `malicious.pkl` un opérateur dangereux `system` du module `nt`, avec une sévérité CRITICAL.

## 4. Choix recommandé

L'image `scoring-api:optimized` est recommandée pour la production.

Elle présente le meilleur compromis entre taille, sécurité et performances. Elle est plus légère que les images naive et BentoML, contient moins de vulnérabilités détectées par Trivy et fonctionne avec un utilisateur non-root.

Le modèle ONNX permet également une inférence rapide, avec une accélération P50 mesurée de x80.3 par rapport au pipeline Scikit-learn.

## 5. Pistes d'amélioration

- Étudier la quantification INT8 du modèle ONNX.
- Évaluer une image distroless pour réduire la surface d'attaque.
- Automatiser les analyses de sécurité dans la CI/CD.
- Ajouter un préchargement du modèle avec un Init Container si nécessaire dans Kubernetes.
- Surveiller régulièrement les vulnérabilités des dépendances et reconstruire les images avec des versions corrigées.