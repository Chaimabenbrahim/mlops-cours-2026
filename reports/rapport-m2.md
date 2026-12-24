# Rapport comparatif — Kubeflow Pipelines vs Airflow (Lab 2)

**Binôme :** À compléter · **Date :** 24/12/2026 · **Machine :** Intel Core i3-10110U @ 2.10 GHz, RAM 12 Go, Windows ·
**Dataset :** fraud-detection-20k

## 1. Contexte

Ce laboratoire consiste à concevoir et comparer un pipeline de Machine Learning destiné à la détection des fraudes financières avec Kubeflow Pipelines (KFP) et Apache Airflow. Le pipeline comprend six étapes : ingestion des données, validation, préparation des features, entraînement du modèle, évaluation et enregistrement du modèle. Il utilise le dataset synthétique fraud-detection-20k, composé de 20 000 transactions, avec la colonne is_fraud comme variable cible et ROC-AUC comme métrique principale. Les composants KFP sont exécutés sous forme de pods Kubernetes dans le cluster local kind. Le DAG Airflow a été développé avec KubernetesPodOperator afin d'exécuter les mêmes étapes dans Kubernetes. Les deux orchestrateurs utilisent la même image Docker du projet et partagent les composants métier, le stockage S3 compatible SeaweedFS ainsi que le suivi des expériences avec MLflow.

## 2. Résultats quantitatifs

| Mesure | KFP | Airflow |
|---|---|---|
| Installation de zéro (min) | Non mesuré | Non exécuté |
| Temps jusqu'au premier run réussi (min) | Non mesuré | Non exécuté |
| Durée d'un run complet (min) | Non mesurée | Non exécutée |
| Relance avec les mêmes paramètres (min) | Non mesurée ; cache observé | Non exécutée |
| Hot-reload : modifier un step et voir le résultat (min) | Non mesuré | Non exécuté |
| Lignes de code propres à l'orchestrateur | À mesurer | À mesurer |
| Mémoire consommée par l'outil (Go, docker stats) | Environ 4 Go pour l'ensemble du cluster kind et ses services | Non mesurée |

Les mesures de durée et de taille n'ont pas toutes été relevées pendant le laboratoire. Elles ne sont donc pas estimées artificiellement. Deux exécutions KFP ont néanmoins été réalisées avec succès.

## 3. Analyse qualitative

### Developer experience

KFP facilite la construction d'un pipeline ML grâce à ses composants, ses entrées et sorties typées et son interface graphique. La compilation du pipeline en YAML permet de le versionner et de le redéployer. Airflow propose une approche basée sur les DAGs Python, avec une bonne lisibilité des dépendances entre tâches. Son KubernetesPodOperator permet d'exécuter les étapes dans des pods Kubernetes.

### Scaling

KFP s'intègre naturellement à Kubernetes : chaque composant peut disposer de ressources CPU et mémoire spécifiques et être exécuté dans un environnement isolé. Airflow permet également de distribuer les tâches avec KubernetesPodOperator. Cependant, le parallélisme et la montée en charge dépendent de la configuration de l'orchestrateur et des ressources disponibles.

### Debugging


KFP fournit une interface permettant de suivre les étapes, leur statut et leurs logs. Les deux exécutions réalisées ont réussi. La seconde exécution a réutilisé le cache pour les étapes d'ingestion, de validation et de préparation, tandis que l'entraînement, l'évaluation et l'enregistrement ont été réexécutés. Airflow propose également une interface de suivi des tâches et de consultation des logs, mais son comportement n'a pas été testé en exécution dans ce laboratoire.

## 4. Recommandation

KFP est particulièrement adapté aux projets de Machine Learning nécessitant des pipelines reproductibles, du caching, le suivi des artefacts et une intégration native avec Kubernetes. Airflow convient davantage à l'orchestration de workflows de données plus généraux, intégrant plusieurs systèmes et traitements. Le choix dépend donc du besoin : KFP pour des workflows ML structurés et Airflow pour des orchestrations de données polyvalentes. Dans les deux cas, les ressources de l'infrastructure doivent être suffisantes.

## 5. Limites de la comparaison

Cette comparaison présente plusieurs limites. Airflow n'a pas été démarré ni exécuté sur la machine, car les ressources mémoire disponibles étaient insuffisantes pour ajouter ce service sans risquer de perturber le cluster Kubernetes existant. Son DAG a toutefois été créé et sa syntaxe Python vérifiée. Les durées d'exécution, les temps d'installation, le hot-reload et la consommation mémoire propre à chaque orchestrateur n'ont donc pas pu être comparés équitablement. Enfin, les tests ont été réalisés sur un cluster Kubernetes local kind et non sur une infrastructure cloud de production comme GKE. Une expérimentation sur une machine plus puissante serait nécessaire pour compléter cette comparaison.
