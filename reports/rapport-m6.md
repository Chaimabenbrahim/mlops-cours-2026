# Rapport — Lab 6 : CI/CD/CT de bout en bout

**Binôme :** [Nour Ridene et Chaima BenBrahim]  
**Fork :** `Chaimabenbrahim/mlops-cours-2026`  
**Dataset :** `fraud-detection-20k`  
**Image utilisée à la fin du laboratoire :** `localhost:5001/scoring-api:2.1.10`  
**Modèle champion :** `scoring-model@champion` — version 9

---

## 1. Architecture

### 1.1 Présentation générale

L'objectif de ce laboratoire est de mettre en place une plateforme MLOps permettant de gérer le cycle de vie d'un modèle de Machine Learning, depuis l'intégration du code jusqu'au réentraînement et au déploiement du modèle.

L'architecture repose sur trois mécanismes principaux :

- **CI (Continuous Integration) :** vérification de la qualité du code, exécution des tests et construction des images Docker.
- **CT (Continuous Training) :** détection de la dérive des données, déclenchement du réentraînement et validation du nouveau modèle.
- **CD (Continuous Deployment) :** déploiement progressif des modèles dans les environnements staging et production à l'aide de Kubernetes et KServe, avec Argo CD pour la gestion GitOps.

### 1.2 Composants utilisés

| Composant | Rôle |
|---|---|
| GitHub | Hébergement du code source et des manifests Kubernetes |
| GitHub Actions | Exécution du lint, des tests et de la construction Docker |
| GHCR | Registre distant prévu pour la publication des images |
| Docker | Construction et exécution des conteneurs |
| Git / Kustomize | Gestion des versions et des configurations Kubernetes |
| Kubernetes | Orchestration des conteneurs |
| Argo CD | Synchronisation GitOps des manifests Kubernetes |
| KServe | Déploiement et exposition de l'API de scoring |
| Evidently | Détection et analyse de la dérive des données |
| Webhook CT | Réception des événements et déclenchement du réentraînement |
| Kubeflow Pipelines (KFP) | Orchestration du pipeline de réentraînement |
| MLflow | Suivi des expériences, des métriques et des versions des modèles |
| SeaweedFS | Stockage des artefacts et des données utilisés par les pipelines |

### 1.3 Flux de fonctionnement

Le fonctionnement général de l'architecture est organisé autour des étapes suivantes :

1. Le développeur dépose le code source et les configurations dans le dépôt GitHub.
2. GitHub Actions récupère le code et exécute les contrôles de qualité avec Ruff et Pytest.
3. Le workflow construit l'image Docker et réalise un test de fumée.
4. Lorsque les conditions de publication sont réunies, l'image peut être publiée dans le registre GHCR.
5. Argo CD surveille le dépôt Git et synchronise les manifests Kubernetes avec le cluster.
6. Kubernetes et KServe assurent le déploiement et l'exposition de l'API de scoring dans les environnements staging et production.
7. Evidently analyse les données et détecte les éventuelles dérives.
8. Lorsqu'une dérive est détectée, le webhook CT reçoit l'événement et déclenche un pipeline Kubeflow.
9. Kubeflow Pipelines exécute les étapes d'ingestion, de validation, de préparation des données, d'entraînement et d'évaluation.
10. MLflow enregistre les expériences, les métriques et les versions des modèles.
11. Le gate de promotion compare le challenger au modèle champion selon les règles définies.
12. Si les conditions sont respectées, le nouveau modèle peut être promu et déployé progressivement.

**Réalisation pratique :** le workflow GitHub Actions #5 a validé le lint, les tests, la construction de l'image Docker et le test de fumée. Les étapes de connexion à GHCR, de publication de l'image et de déploiement staging ont été ignorées lors de cette exécution.

Pour les tests de déploiement locaux, nous avons construit et publié l'image `2.1.10` dans le registre Docker local `localhost:5001`. Les manifests Kubernetes ont ensuite été appliqués manuellement avec `kubectl apply -k`. Les applications Argo CD sont restées Healthy, mais OutOfSync, car les modifications locales n'étaient pas synchronisées avec le dépôt GitHub.

### 1.4 Schéma logique des échanges

```text
                    DEVELOPPEUR
                         |
                         v
                       GITHUB
                         |
                         v
                  GITHUB ACTIONS
                   /           \
                  v             v
             RUFF + PYTEST   DOCKER BUILD
                                |
                                v
                         REGISTRE D'IMAGES
                          GHCR / LOCAL
                                |
                                v
                       KUBERNETES + KSERVE
                          /          \
                         v            v
                      STAGING       PRODUCTION
                         |             |
                         v             v
                    API SCORING    API SCORING


              DETECTION DE DERIVE DES DONNEES
                           |
                           v
                        EVIDENTLY
                           |
                           v
                       WEBHOOK CT
                           |
                           v
                  KUBEFLOW PIPELINES
                           |
             +-------------+-------------+
             |             |             |
             v             v             v
          INGESTION    ENTRAINEMENT   EVALUATION
             |             |             |
             +-------------+-------------+
                           |
                           v
                         MLFLOW
                           |
                           v
                     PROMOTION GATE
                           |
                           v
                   NOUVEAU CHAMPION
                           |
                           v
                    EXPORT DU MODELE
                           |
                           v
                   DEPLOIEMENT KSERVE
```

**Remarque :** ce schéma présente l'architecture cible du laboratoire. Certaines étapes ont été validées séparément et localement, sans exécuter le cycle complet automatisé de publication et de déploiement sur GitHub.

---

## 2. Temps du cycle

### 2.1 Exécution du pipeline CT

Une dérive des données a été détectée avec Evidently.

Les résultats de la détection ont montré :

- Un taux de dérive de 70 %.
- Sept variables affectées.
- Un événement transmis au webhook CT.
- Le déclenchement d'un pipeline Kubeflow Pipelines.

**Identifiant du run KFP :**

`b652e7fa-5604-4d5a-9561-07279adcc408`

**Nom du run :**

`ct-evidently-drift-20261231-230935`

**Statut :** `Succeeded`

**Durée totale :** 10 min 32 s.

Le pipeline a exécuté avec succès les tâches suivantes :

1. `ingest-ct-data`
2. `validate-data`
3. `prepare-features`
4. `train-model`
5. `evaluate-model`
6. `register-challenger`
7. `promotion-gate`

### 2.2 Durée des différentes étapes

| Étape | Durée |
|---|---|
| Détection de dérive → déclenchement KFP | Non mesurée |
| Pipeline CT complet (ingestion → promotion gate) | 10 min 32 s |
| Commit du modèle → publication de l'image par CI | Non exécuté automatiquement |
| Publication de l'image → déploiement staging | Non mesurée |
| Canary 10 % → promotion 100 % | Non mesurée |
| **Cycle complet automatique** | **Non mesuré** |

Le pipeline CT constitue la principale étape dont la durée a été mesurée, avec 10 min 32 s.

Plusieurs optimisations peuvent permettre de réduire cette durée :

- Mettre en cache les dépendances Python.
- Optimiser les étapes d'entraînement.
- Paralléliser les opérations indépendantes.
- Optimiser le téléchargement et le stockage des artefacts.
- Utiliser des ressources de calcul adaptées.

**Limitation :** le cycle automatique complet décrit dans l'étape 9.3 du laboratoire n'a pas été exécuté, car il aurait nécessité des modifications et des push sur le dépôt GitHub partagé. Les différentes validations ont été réalisées localement et séparément.

---

## 3. Gates et décisions

### 3.1 Gate de promotion KFP

Après le réentraînement, le pipeline a enregistré un nouveau modèle challenger, version 9.

Ce challenger a été comparé au modèle champion précédent, version 8, selon les métriques utilisées par le gate de promotion.

**Résultats de l'évaluation :**

| Métrique | Challenger v9 | Champion v8 |
|---|---:|---:|
| ROC AUC | 0,9406 | 0,9206 |
| Business cost | 261 | 632 |

### Règles de promotion

Deux conditions principales ont été vérifiées :

1. Le ROC AUC doit être supérieur ou égal à 0,70.
2. Le coût métier du challenger doit être inférieur ou égal à celui du champion.

**Résultat des vérifications :**

| Règle | Résultat |
|---|---|
| ROC AUC ≥ 0,70 | OK |
| Business cost ≤ 632 | OK |

Le challenger v9 a obtenu un ROC AUC de 0,9406, supérieur à celui du champion v8, qui était de 0,9206.

Le coût métier est passé de 632 à 261, soit une diminution de 371 unités, correspondant à une réduction d'environ 58,7 %.

**Décision :** les conditions de promotion ont été respectées. Le gate KFP a retourné le résultat `promoted`, et la version 9 est devenue le nouveau modèle champion dans MLflow.

### 3.2 Déploiement Canary avec KServe

Le déploiement progressif a été testé dans l'environnement de production local avec KServe.

La configuration initiale du Canary a défini une répartition de 10 % du trafic vers la nouvelle version.

Un test de 200 requêtes HTTP a donné les résultats suivants :

| Version servie | Nombre de réponses | Pourcentage observé |
|---|---:|---:|
| Ancienne version 2.0.0 | 171 | 85,5 % |
| Nouvelle version 2.1.10 | 29 | 14,5 % |
| **Total** | **200** | **100 %** |

La répartition observée est proche de la répartition configurée de 90 % pour l'ancienne version et de 10 % pour la nouvelle version. Une variation est possible sur un échantillon limité de requêtes.

Après vérification du fonctionnement de la nouvelle version, le trafic a été promu à 100 % vers celle-ci.

### 3.3 Vérification finale du déploiement

La requête HTTP envoyée vers l'endpoint `/version` a retourné :

```json
{
  "version": "2.1.10",
  "model_version": "9"
}
```

Le service KServe a retourné :

- `READY=True`
- `LATEST=100`
- Nouvelle révision : `scoring-model-predictor-00007`

Les tests ont confirmé que l'API de scoring utilisait bien la version 2.1.10 avec le modèle version 9.

**Décision finale :** promotion complète de la nouvelle version 2.1.10 dans l'environnement de production local.

---

## 4. Points d'attention

### 4.1 Sécurité du webhook

Le webhook CT représente un point sensible de l'architecture, car il peut déclencher un pipeline de réentraînement.

Pour sécuriser ce composant, il est nécessaire de :

- Protéger l'endpoint avec un jeton d'authentification.
- Éviter son exposition publique sans contrôle d'accès.
- Vérifier l'origine et le contenu des événements reçus.
- Limiter les permissions du compte utilisé par le webhook.
- Éviter de stocker les jetons directement dans le dépôt Git.

### 4.2 Validation automatique et humaine

Le pipeline utilise des gates automatiques pour vérifier les performances du nouveau modèle avant sa promotion.

Une validation humaine supplémentaire peut être ajoutée avant le déploiement en production, notamment lorsque les conséquences métier d'une mauvaise prédiction sont importantes.

### 4.3 Stratégie de retour arrière

En cas de dégradation des performances ou d'erreur après déploiement, plusieurs actions peuvent être envisagées :

- Ramener le trafic Canary à 0 %.
- Réorienter le trafic vers la version précédente.
- Restaurer l'ancienne version du modèle.
- Restaurer les manifests Git de la version stable.
- Vérifier que KServe sert effectivement l'ancienne version.

### 4.4 Gestion des secrets

Les secrets et les jetons d'accès ne doivent pas être enregistrés dans Git.

Ils doivent être stockés dans des mécanismes sécurisés, tels que Kubernetes Secrets ou un gestionnaire de secrets externe.

L'accès doit être limité aux composants qui en ont besoin.

---

## 5. Différences avec un environnement de production réel

La plateforme réalisée dans ce laboratoire constitue une base de travail MLOps. Plusieurs améliorations seraient nécessaires dans un environnement de production réel.

### 5.1 Sécurité

- Utiliser un gestionnaire de secrets centralisé.
- Déployer le webhook et le bot CT dans le cluster.
- Utiliser des jetons avec des permissions minimales.
- Mettre en place une authentification et une journalisation des accès.

### 5.2 Gestion des déploiements

- Utiliser des Pull Requests pour les modifications GitOps.
- Ajouter une validation humaine avant la promotion en production.
- Séparer les environnements de développement, staging et production.
- Mettre en place des stratégies de rollback automatisées.
- Synchroniser les configurations locales et distantes avec une procédure GitOps contrôlée.

### 5.3 Supervision et fiabilité

- Ajouter une surveillance des performances des API.
- Surveiller la qualité des prédictions et les métriques métier.
- Mettre en place une stratégie de sauvegarde et de reprise après sinistre (Disaster Recovery).
- Conserver un historique des versions et des décisions de promotion.
- Utiliser des données récentes et correctement étiquetées pour l'évaluation des modèles.

### 5.4 Industrialisation

- Automatiser davantage le cycle complet CI/CD/CT.
- Utiliser un registre d'images sécurisé et centralisé.
- Mettre en place des alertes en cas de dérive ou d'échec.
- Renforcer la traçabilité des expériences, des modèles et des déploiements.

---

## 6. Preuves de validation

Les différentes étapes du laboratoire ont été vérifiées à partir des résultats des commandes, des journaux d'exécution et des interfaces des outils utilisés. Aucune capture d'écran n'est nécessaire pour présenter ces résultats.

### 6.1 GitHub Actions

Le workflow CI scoring #5, exécuté le 31/12/2026 sur la branche `lab/m6-cicd`, s'est terminé avec succès.

Les étapes suivantes ont été validées :

- Lint et tests : réussis.
- Construction de l'image Docker scoring-api : réussie.
- Test de fumée de l'API : réussi.
- Publication sur GHCR : non exécutée.
- Déploiement staging par le workflow : non exécuté.

### 6.2 Kubeflow Pipelines

Le pipeline CT `ct-evidently-drift-20261231-230935` a terminé avec le statut `Succeeded`.

Les tâches suivantes ont été exécutées avec succès :

- Ingestion des données.
- Validation des données.
- Préparation des variables.
- Entraînement du modèle.
- Évaluation du modèle.
- Enregistrement du challenger.
- Gate de promotion.

La durée observée de cette exécution était de 10 min 32 s.

### 6.3 MLflow

Le modèle `scoring-model` version 9 a été enregistré et promu comme nouveau champion.

Résultats de la promotion :

| Indicateur | Challenger v9 | Champion v8 |
|---|---:|---:|
| ROC AUC | 0,9406 | 0,9206 |
| Coût métier | 261 | 632 |

Les règles de validation et de promotion ont été satisfaites. L'alias `champion` pointe désormais vers la version 9.

### 6.4 KServe — Staging

Le modèle version 9 a été déployé dans l'environnement staging avec l'image `localhost:5001/scoring-api:2.1.10`.

Le service InferenceService `scoring-model` était `READY=True`.

Le test de l'endpoint `/version` a retourné :

```json
{
  "version": "2.1.10",
  "model_version": "9"
}
```

Un test de prédiction a également retourné une réponse HTTP 200.

### 6.5 KServe — Production

Le déploiement en production a été réalisé progressivement avec KServe.

- Déploiement initial du nouveau modèle avec un trafic Canary configuré à 10 %.
- Vérification sur 200 requêtes HTTP : 171 réponses pour l'ancienne version 2.0.0 et 29 pour la nouvelle version 2.1.10.
- Promotion finale du nouveau modèle à 100 % du trafic.
- Vérification finale : `READY=True` et `LATEST=100`.

L'endpoint `/version` a retourné :

```json
{
  "version": "2.1.10",
  "model_version": "9"
}
```

### 6.6 Argo CD

Les applications `scoring-staging` et `scoring-prod` étaient `Healthy` lors de la dernière vérification.

Elles étaient cependant `OutOfSync`, car les manifests Kubernetes avaient été modifiés localement pour les tests sans synchronisation de ces modifications avec la configuration présente sur GitHub.

La synchronisation automatique de production a été temporairement suspendue afin d'éviter que les manifests distants ne remplacent les modifications locales testées.

Ces résultats confirment le fonctionnement des principaux composants du laboratoire, tout en identifiant les étapes GitOps et de release automatique qui restent à finaliser.

## Conclusion

Ce laboratoire a permis de mettre en place et de tester plusieurs mécanismes essentiels d'une architecture MLOps intégrant l'intégration continue, la détection de dérive, le réentraînement continu, la validation des modèles et leur déploiement progressif.

Le pipeline CT a été exécuté avec succès dans Kubeflow Pipelines. Le challenger version 9 a satisfait les règles de promotion, avec un ROC AUC de 0,9406 et un coût métier de 261, contre 632 pour le champion précédent.

Le modèle version 9 a ensuite été exporté au format ONNX et déployé localement dans les environnements staging et production avec KServe. Le test Canary a été effectué, puis le trafic a été promu à 100 % vers la nouvelle version.

Les vérifications GitHub Actions ont également confirmé le bon fonctionnement du lint, des tests et de la construction de l'image Docker.

Certaines étapes, notamment la publication GHCR par le workflow observé, la synchronisation GitOps des modifications locales et l'automatisation complète du cycle de release, restent à valider.

Le laboratoire a ainsi permis de comprendre et de mettre en pratique les principaux mécanismes nécessaires à l'industrialisation et à la supervision du cycle de vie d'un modèle de Machine Learning.