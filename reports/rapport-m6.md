# Rapport — Lab 6 : CI/CD/CT de bout en bout

Binôme : Chaimabenbrahim (second membre à compléter) · Fork : `Chaimabenbrahim/mlops-cours-2026` ·
Dataset : `fraud-detection-20k` · Image en prod à la fin du lab :
`localhost:5001/scoring-api:2.1.44` · `@champion` : v9

## 1. Architecture

```text
CI (GitHub)   poste --push--> PR : GitHub Actions (ruff, pytest, build, test de fumée)
CT            trigger_ct detect --pousse--> rapport de dérive et lot dans MLflow
              trigger_ct --POST avec jeton--> webhook --soumet--> pipeline KFP
              pipeline KFP --enregistre--> modèle dans MLflow (@champion si la gate passe)
Release       gitops release --tire--> @champion depuis MLflow, exporte en ONNX
Build local   poste --docker push--> registry localhost:5001
GitOps        poste --git push--> serveur Git dans le cluster (gitops-e2e)
CD            Argo CD --tire--> serveur Git, applique k8s/overlays/{staging,prod}
Serving       KServe/Knative --tire--> images du registry local
```

Écart avec le parcours principal du guide : nous avons utilisé l'alternative locale (build Docker
sur le poste, registry `localhost:5001`, serveur Git dans le cluster) au lieu de GHCR. La CI
GitHub Actions a été validée sur la PR #8, sans publication d'image.

La mise en production de v9 a été **lancée à la main** (`gitops release --local-ci`), et non
automatiquement par le webhook.

## 2. Temps du cycle

Démonstration du 30/12/2026, avec des interruptions entre les étapes.

| Étape | Début | Fin | Durée |
|---|---|---|---|
| Dérive détectée → entraînement du run réussi | 13:51:17 | 14:17:30 | 26 min 13 s |
| Entraînement → modèle v9 enregistré | 14:17:30 | 14:21:22 | 3 min 52 s |
| Attente avant la mise en production (lancement manuel) | 14:21:22 | 21:29:52 | 7 h 08 min |
| Commit du modèle → image en staging (Git) | 21:29:52 | 21:49:44 | 19 min 52 s |
| Commit staging → canary 10 % en prod (Git) | 21:49:44 | 22:01:02 | 11 min 18 s |
| Canary 10 % → commit de promotion 100 % | 22:01:02 | 22:04:38 | 3 min 36 s |
| **Cycle complet** | 13:51:17 | 22:04:38 | **8 h 13 min** |

Sources : runs et version de modèle MLflow, `git log --date=iso` sur le dépôt du cluster.

L'attente avant le lancement manuel domine. Pour la raccourcir, le webhook devrait enchaîner la
mise en production après une gate réussie. Les autres durées incluent des incidents :

- un premier run KFP a échoué (image `scoring-pipeline:1.3.1` absente du registry) ;
- `git push` est resté bloqué avec Git pour Windows vers le serveur `git://`, corrigé par
  `git config sendpack.sideband false` ;
- le poste (12 Go de RAM, environ 8 Go pour Docker) a souvent saturé (`TLS handshake timeout`).
  Nous avons mis des composants en pause pour alléger le cluster.

## 3. Gates et décisions

- **CI (PR #8) :** `Lint + tests` et `Image scoring-api` réussis.
- **Dérive :** 7 colonnes sur 10 (70 %), au-dessus du seuil de 10 % du webhook.
- **Webhook :** une requête sans jeton est refusée.
- **Gate de promotion (KFP, run `9a84d727`) :** réussie. Challenger v9 : ROC AUC 0,9406, coût
  métier 853 ; ancien champion : v8. Décision : v9 devient `@champion`.
- **Export ONNX :** 4000 lignes comparées, 100 % de décisions identiques (seuil 0,167).
- **Canary de v9 :** 10 %, puis analyse automatique simple (50 prédictions sur la nouvelle
  révision : réponses valides et probabilités entre 0 et 1), puis promotion à 100 %. Cette analyse
  ne compare ni les erreurs, ni la latence, ni les métriques métier avec l'ancienne version.
- **Essais précédents (image 2.1.38) :** canary 10 %, retour à 0 % (la prod répond `2.0.0`),
  puis promotion manuelle à 100 %.

## 4. Points d'attention

- **Webhook :** jeton dans `.env` (ignoré par Git), écoute sur `127.0.0.1` seulement.
- **Secrets :** le mot de passe administrateur initial d'Argo CD a été affiché et copié hors du
  terminal ; il doit être changé. Les identifiants S3 sont ceux, publics, du TP.
- **Retour arrière :** `gitops canary 0` change seulement le trafic. `gitops rollback` peut aussi
  redéplacer `@champion`.
- **Gate humaine :** avant la prod, nous garderions une validation humaine tant que l'analyse du
  canary reste aussi simple.
- **Staging en veille :** après une mise à l'échelle à zéro, l'état KServe du staging peut rester
  `InProgress` (Argo CD affiche `Progressing`) alors que le service répond. Une annotation sur
  l'InferenceService, pod réveillé, a remis le statut à `Healthy`.
- **Faux positif de `check-m6` :** avec notre dataset, `positive_class` vaut `1`. La vérification
  « aucun nom de colonne en dur » signale donc les drapeaux `"1"` des variables d'environnement
  (`trigger_ct.py`, `check.sh`), qui ne sont pas des noms de colonnes. Nous n'avons pas assoupli le
  test.

## 5. Différences avec la prod

- Registry et serveur Git distants, authentifiés et sauvegardés (le serveur Git du TP accepte les
  écritures anonymes et perd son contenu si son pod est recréé).
- Secrets gérés par un gestionnaire dédié, et jetons à droits limités.
- Bot dans le cluster et pull request relue avant tout déploiement.
- Environnements séparés et cluster dimensionné avec de la marge.
- Analyse du canary sur des métriques (erreurs, latence, métier).
- Données récentes, réelles et étiquetées à la place de la dérive simulée.

## 6. Captures d'écran

À joindre avant le rendu :

1. Rapport Evidently (7 colonnes sur 10).
2. CI verte de la PR #8.
3. Argo CD, état des applications.
4. `kubectl get isvc -n scoring` et `/version` (`2.1.44`, modèle 9).
5. Run KFP et rapport de la gate.
