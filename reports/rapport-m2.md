Rapport comparatif — Kubeflow Pipelines vs Airflow (Lab 2)

Binôme : [Chaima Ben Brahim] · Date : 25/12/2026 · Machine : ASUS VivoBook X515EP (Intel Core i5-1135G7, 16 Go RAM, Windows 11) · Dataset : fraud-detection-20k

## 1. Contexte

Ce laboratoire compare deux orchestrateurs pour un pipeline de scoring de fraude composé de six étapes : ingestion, validation, préparation des données, entraînement, évaluation et enregistrement du modèle. Le dataset fraud-detection-20k contient 20 000 transactions. Avec Kubeflow Pipelines (KFP), les étapes s'exécutent sous forme de composants dans des pods Kubernetes du cluster kind. Avec Airflow, le DAG scoring_dag utilise KubernetesPodOperator pour lancer les étapes dans des pods. Les deux orchestrateurs utilisent l'image Docker localhost:5001/scoring-pipeline:1.0.0, les mêmes scripts de traitement et les services MLflow et stockage S3. Cela permet de comparer principalement l'orchestration plutôt que deux implémentations différentes.

## 2. Resultats quantitatifs

Mesure

KFP

Airflow

Installation de zéro (min)

Non mesuré

Non mesuré

Temps jusqu'au premier run réussi (min)

Non mesuré

Non mesuré

Durée d'un run complet (min)

Non relevée

3 min 06 s

Relance avec les mêmes paramètres (min)

Non chronométrée ; cache vérifié

Non mesurée

Hot-reload : modifier un step et voir le résultat (min)

Non testé

Non testé

Lignes de code propres à l'orchestrateur

90

73

Mémoire consommée par l'outil (Go, docker stats)

Non isolable

Environ 1,9 Gio pour les conteneurs Airflow observés

Les deux orchestrateurs ont exécuté leurs six étapes avec succès. Une seconde exécution KFP a confirmé la réutilisation du cache pour l'ingestion, la validation et la préparation. Les étapes d'entraînement, d'évaluation et d'enregistrement ont été réexécutées. La mémoire KFP n'a pas pu être isolée, car ses pods partagent les conteneurs des nœuds kind avec d'autres services.

Les métriques observées dans MLflow comprennent un ROC AUC de 0,9406, un F1 de 0,5714, une précision de 0,8406, un rappel de 0,4328 et un coût métier de 261.

## 3. Analyse qualitative

Developer experience

KFP offre une interface visuelle pratique pour suivre les composants, leurs entrées et sorties, ainsi que les exécutions et le cache. Airflow propose une définition du DAG en Python, lisible et flexible, avec une interface claire pour déclencher les tâches et suivre leur état. KFP demande de comprendre les composants et la compilation du pipeline ; Airflow demande de maîtriser les DAG et les opérateurs.

Scaling

Les deux solutions s'appuient sur Kubernetes pour exécuter les tâches dans des pods. Elles peuvent donc bénéficier des ressources et de l'élasticité du cluster. KFP est orienté pipelines ML et facilite la gestion des artefacts et du cache. Airflow est plus généraliste et convient à l'orchestration de workflows variés.

Debugging

KFP permet d'inspecter les journaux et l'état de chaque composant depuis son interface. Airflow donne accès aux logs de chaque tâche et facilite l'identification de l'étape en échec. Dans les deux cas, MLflow apporte la traçabilité des expériences et des modèles.

## 4. Recommandation

Je recommande KFP pour les workflows de machine learning exécutés sur Kubernetes, notamment lorsque le suivi des artefacts, le cache et la reproductibilité sont importants. Airflow est préférable pour orchestrer des workflows plus larges, qui peuvent intégrer des traitements ML mais aussi des tâches de données et des services externes. Le choix dépend donc du besoin : pipeline ML spécialisé avec KFP, orchestration généraliste avec Airflow.

## 5. Limites de la comparaison

Ce laboratoire ne permet pas de conclure sur les performances à grande échelle ni sur le coût réel en production. Les temps d'installation, de premier lancement, de hot-reload et plusieurs durées d'exécution n'ont pas été chronométrés. La mémoire KFP n'a pas pu être mesurée indépendamment des nœuds kind. Enfin, les deux outils ont été testés sur une seule machine et un seul dataset ; les résultats ne sont donc pas généralisables à tous les environnements.