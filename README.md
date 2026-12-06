<div align="center">
  <img src="Mobile-MakeMeLearn/app/src/main/res/mipmap-xxxhdpi/ic_launcher_round.png" alt="Logo OrgMe" width="128" />
  <h1>OrgMe</h1>
  <p><strong>Dis ce que tu veux apprendre, OrgMe essaie de construire et de tenir ton parcours.</strong></p>
</div>

OrgMe part d'un objectif exprimé en vrac (« je veux apprendre le deep learning », « organise ma semaine ») et essaye d'en faire quelque chose d'utilisable : un parcours découpé en modules, des ressources, des séances posées dans un calendrier, et un suivi de ce qui a été réellement fait.

Le backend est en FastAPI, avec DeepAgents et LangGraph pour la partie agentique. L'application est en Kotlin / Jetpack Compose sur Android. Le projet est en développement actif : une partie fonctionne, une partie est bancale, une partie n'existe pas encore. C'est détaillé plus bas.

## Où on en est

Ce qui marche aujourd'hui :

- l'API REST et le flux SSE, avec authentification JWT/OIDC et données isolées par utilisateur ;
- les agents DeepAgents avec leurs outils, permissions, demandes d'approbation et reprise après interruption ;
- les checkpoints des runs en PostgreSQL ;
- le routage entre plusieurs fournisseurs de modèles, avec bascule en cas d'échec ;
- la génération de parcours et de ressources ;
- la planification des séances dans le calendrier ;
- la mémoire, les préférences et les notifications in-app ;
- l'outbox transactionnelle, l'audit et les métriques ;
- l'application Android (accueil, assistant, planning, apprentissage, profil, connexion).

Ce qui est partiel :

- la connexion aux calendriers Google et Outlook : le code OAuth et la synchronisation existent, mais il faut vos propres identifiants d'application ;
- les notifications : elles sont locales sur Android, il n'y a pas de push distant ;
- la recherche web des ressources : elle dépend d'une clé Tavily.

Ce qui n'existe pas encore :

- le mode hors-ligne sur mobile (pas de base locale ni de file de synchronisation, seulement le `DataStore` pour la session) ;
- les fonctions sociales (partage, mentorat) ;
- MCP et l'exécution de code en sandbox ;
- l'abonnement et la facturation.

## Architecture

![Architecture OrgMe](uml/excalidraw/architecture.svg)

*Source éditable : [`uml/excalidraw/architecture.excalidraw`](uml/excalidraw/architecture.excalidraw).*

On peut voir le système en quatre plans :

1. l'application Android, qui affiche et envoie les actions ;
2. l'API FastAPI, qui authentifie, valide, parle aux services et diffuse les événements ;
3. le runtime agentique (DeepAgents/LangGraph), qui planifie, appelle des outils et reprend après une interruption ;
4. les données : PostgreSQL (métier et checkpoints), Redis (Celery et événements), le stockage des fichiers.

La règle qui tient tout ça : ce qui doit rester vrai est décidé par le code déterministe, pas par le modèle. Un LLM propose un découpage, une ressource ou un ordre de séances. Un service vérifie les droits, valide le schéma et écrit en base. Un checkpoint garde l'état d'exécution, il ne remplace pas les tables métier.

Le détail des couches est dans [`Agentic-MakeMeLearn/README.md`](Agentic-MakeMeLearn/README.md).

## Le domaine

```text
Objectif → Roadmap → Module → Activité → Ressource → Progression
```

Un objectif appartient à un utilisateur. Une roadmap est un chemin versionné vers cet objectif. Un module regroupe des activités, une activité a une durée estimée et finit un jour dans un créneau. Une ressource est attachée à une activité avec sa provenance. La progression garde la trace de ce qui a été fait, et une révision de planning explique pourquoi le calendrier a changé.

Les vues de conception (parcours, ressources, maîtrise, agents, continuité, social) sont dans [`uml/`](uml/README.md).

## Un run, de bout en bout

![Cycle d'un run](uml/excalidraw/run-lifecycle.svg)

*Source éditable : [`uml/excalidraw/run-lifecycle.excalidraw`](uml/excalidraw/run-lifecycle.excalidraw).*

L'utilisateur envoie un message. L'API écrit le message et un run `pending`, puis répond 202 tout de suite. Un worker Celery prend le run et exécute le graphe agentique avec un `thread_id`.

Si l'agent veut faire une action sensible, le graphe s'arrête et une approbation est créée. L'utilisateur approuve ou refuse depuis l'app, et c'est un worker qui reprend le run (`resume_agent_run`), pas la requête HTTP : une erreur de fournisseur ne doit pas se transformer en 500 puis en boucle de retry côté client. La décision est idempotente, et un verrou sur le run évite qu'un double appui ne rejoue l'agent deux fois.

Avant de terminer, le runtime vérifie que la réponse n'affirme pas une action qui n'a pas été exécutée par un outil. Si c'est le cas, le modèle a une chance de se corriger, sinon le run échoue avec un message clair.

Les événements du run passent par Redis en SSE. Le mobile les suit, et retombe sur du polling du statut si le flux se coupe (tunnel instable, réseau mobile, etc.).

## La planification

![Planification](uml/excalidraw/scheduling.svg)

*Source éditable : [`uml/excalidraw/scheduling.excalidraw`](uml/excalidraw/scheduling.excalidraw).*

Le planificateur décide quand placer chaque activité. Quelques règles qu'il applique :

- tout ce qui existe déjà compte comme occupé : sport, stage, cours, séances des autres parcours, événements importés. Seules les séances du parcours en cours sont replanifiées ;
- l'horizon vient de la demande de l'utilisateur. L'outil agent exige `days` : « cette semaine » donne 7, « 3 semaines » donne 21. Il n'y a pas de valeur par défaut cachée ;
- les activités sont réparties sur l'horizon (l'activité *i* sur *N* ne peut pas être posée avant *i × horizon / N*), pas entassées sur le premier jour ;
- il y a un plafond par jour (objectif hebdomadaire divisé par les jours actifs) et un plafond par semaine ;
- chaque passage écrit une révision immuable du planning, avec les rappels et l'événement outbox correspondants.

## L'application mobile

Cinq écrans principaux : accueil, assistant, planning, apprentissage, profil, plus l'écran de connexion. Sous le capot : Compose pour l'UI, un ViewModel unique avec un `StateFlow`, Retrofit/Moshi/OkHttp pour l'API, et `DataStore` pour la session et les préférences.

Quelques captures de l'application :

### Assistant : l'atelier DeepAgents

<img src="uml/render/WhatsApp%20Image%202026-12-06%20at%2013.25.24.jpeg" alt="Assistant DeepAgents" width="300" />

La demande (« planifier ma journée ») est routée vers les sous-agents `general`, `document.analyst` et `learning_...`. La réponse construit un parcours et pose les prochaines séances sur les concepts qui méritent le plus d'attention.

### Planning : l'emploi du temps

<img src="uml/render/WhatsApp%20Image%202026-12-06%20at%2013.26.31.jpeg" alt="Planning de la journée" width="300" />

La journée du 6 décembre avec les séances fixes et flexibles (88 % fixe, 13 % flexible), les onglets Révisions et Sync & ICS : analyse de la cascade traditionnelle, sport, journal de stage Senelec.

### Apprentissage : le détail d'une activité

<img src="uml/render/WhatsApp%20Image%202026-12-06%20at%2013.27.12.jpeg" alt="Détail d'une activité" width="300" />

Une séance du parcours : créneau, objectifs, statut « Planifié » et ressources recommandées, chacune avec la raison de sa sélection et son lien.

### Apprentissage : la bibliothèque du parcours

<img src="uml/render/WhatsApp%20Image%202026-12-06%20at%2013.28.21.jpeg" alt="Bibliothèque du parcours" width="300" />

L'activité à faire sur la synthèse vocale S2S, sa durée, et les ressources du parcours avec l'explication de leur pertinence.

### Assistant : les runs et la bascule de fournisseur

<img src="uml/render/WhatsApp%20Image%202026-12-06%20at%2013.29.33.jpeg" alt="Runs de l'assistant" width="300" />

Une exécution en cours : Groq renvoie une erreur de quota (`rate_limit`), le système bascule vers `gemini/gemini-3.6-flash`, puis la réponse reprend sur ce fournisseur.

La connexion se fait par OIDC (Authorization Code + PKCE, retour par deep link). En développement, un login par e-mail est disponible si `APP_ENV=development` et `OIDC_DEV_LOGIN=true`. À ne pas laisser actif derrière un tunnel public.

Pour compiler :

```powershell
cd Mobile-MakeMeLearn
gradle :app:assembleDebug
```

Ou simplement ouvrir le dossier dans Android Studio. L'adresse du backend se règle dans `DynamicServerClient.DEFAULT_BASE_URL` : `http://10.0.2.2:8000/` pour l'émulateur, l'URL du tunnel ou l'adresse réseau pour un téléphone.

## Lancer le backend

Avec Docker Compose :

```powershell
cd Agentic-MakeMeLearn
if (-not (Test-Path .env)) { Copy-Item .env.docker.example .env }
# renseigner SECRET_KEY, POSTGRES_PASSWORD et au moins une clé de fournisseur
docker compose up -d --build
docker compose ps
Invoke-RestMethod http://127.0.0.1:8000/health
```

La doc interactive est sur `http://127.0.0.1:8000/docs`.

Les services sont exposés sur des ports hôte dédiés (PostgreSQL `55432`, Redis `56379`) pour ne jamais dépendre d'une installation locale. Surchargez-les avec `POSTGRES_PORT` / `REDIS_PORT` si ces ports sont déjà pris.

En développement natif :

```powershell
cd Agentic-MakeMeLearn
python -m venv venv
.\venv\Scripts\Activate.ps1
pip install -e ".[dev]"
uvicorn app.main:app --reload
```

Et un worker Celery dans un autre terminal :

```powershell
.\venv\Scripts\python.exe scripts\dev_worker.py
```

Pour tester depuis un téléphone, le service ngrok de Compose expose l'API publiquement :

```env
NGROK_AUTHTOKEN=...
NGROK_URL=https://votre-domaine.ngrok-free.dev
```

```powershell
docker compose up -d ngrok
```

Le tableau de bord local est sur `http://127.0.0.1:4040`. Reporter l'URL publique dans l'app avant de reconstruire l'APK.

## Configuration

Le backend lit `.env` (jamais versionné). Les fichiers `.env.example` et `.env.docker.example` listent les variables.

| Variable | Rôle |
|---|---|
| `APP_ENV`, `DEBUG` | Environnement (`development`, `test`, `production`) et mode debug |
| `SECRET_KEY` | Signature des tokens (32 caractères minimum) |
| `POSTGRES_PASSWORD` | Mot de passe PostgreSQL pour Compose |
| `DATABASE_URL` | Connexion SQLAlchemy (`postgresql+asyncpg://...`) |
| `CHECKPOINT_DATABASE_URL` | Connexion des checkpoints LangGraph (optionnelle) |
| `REDIS_URL` | Broker Celery et événements SSE |
| `GEMINI_API_KEY`, `GROQ_API_KEY`, ... | Clés des fournisseurs (au moins une) |
| `SUMMARIZATION_MODEL` | Modèle utilisé pour résumer le contexte (optionnel) |
| `TAVILY_API_KEY` | Recherche de ressources web (optionnel) |
| `OIDC_ENABLED`, `OIDC_ISSUER`, `OIDC_CLIENT_ID` | Connexion via navigateur |
| `OIDC_DEV_LOGIN` | Login e-mail de développement, ignoré en production |
| `ACCESS_TOKEN_TTL_SECONDS` | Durée de vie du token (28 800 s par défaut) |
| `NGROK_AUTHTOKEN`, `NGROK_URL` | Tunnel de test mobile |

Les secrets ne vont ni dans le code, ni dans un log, ni dans un fichier partagé.

## API

Tout est préfixé par `/api/v1`, et la doc OpenAPI complète est sur `/docs`.

| Préfixe | Rôle |
|---|---|
| `/auth` | Configuration OIDC, échange de code, dev login, session |
| `/users` | Inscription et compte |
| `/goals` | Objectifs d'apprentissage |
| `/roadmaps` | Génération, lecture et planification des parcours |
| `/learning` | Activités, progression, notes |
| `/files` | Upload et lecture des ressources |
| `/documents` | Analyse de documents |
| `/conversations` | Fils et messages |
| `/agents` | Chat, runs, streaming, annulation, approbations |
| `/calendar` | Événements, import/export ICS, révisions |
| `/calendar/connections` | Connexions Google/Outlook |
| `/notifications` | Liste, compteur non lu, marquage lu |
| `/memory` | Mémoire durable |
| `/preferences` | Préférences |
| `/evaluation` | Rapport d'évaluation |
| `/observability` | Métriques et audit |

Les dates et identifiants sont en ISO. Un `401` veut dire « non authentifié », pas forcément « session expirée ». Un `202` veut dire « accepté, un worker va le faire ».

## Tests

```powershell
cd Agentic-MakeMeLearn
docker compose exec postgres createdb -U postgres agentic_test
$env:TEST_DATABASE_URL = "postgresql+asyncpg://postgres:MOT_DE_PASSE@127.0.0.1:55432/agentic_test"
venv\Scripts\python -m pytest
```

Il y a 29 modules de tests : unitaires, intégration, agents, backends, sécurité, endpoints. Sans `TEST_DATABASE_URL`, les tests qui ont besoin de PostgreSQL sont ignorés. Avec une base, trois tests échouent encore pour des raisons d'environnement ou d'attentes obsolètes (un test API, deux tests du middleware de fallback) : c'est de la dette, pas des régressions produit.

## Limites

- Les quotas des fournisseurs sont réels. Les offres gratuites (8 000 tokens/minute chez Groq, 20 requêtes/jour chez Gemini, par exemple) provoquent des erreurs 429 ou 413. Le système bascule de fournisseur ou échoue proprement, mais il ne crée pas de quota.
- Le tunnel ngrok est fragile : coupures DNS, sessions fermées. L'app resynchronise quand ça revient.
- Le hors-ligne complet n'est pas livré.
- La qualité pédagogique dépend du modèle et des sources. Une ressource peut être obsolète, d'où la vérification et la validation humaine.
- Les données de bien-être (fatigue, humeur, sommeil), si elles sont ajoutées, demandent un consentement explicite et une vraie politique de conservation.
- Le dev login et le tunnel public ne sont pas des dispositifs de production.

## Documentation

- [`Agentic-MakeMeLearn/README.md`](Agentic-MakeMeLearn/README.md) : architecture détaillée du backend
- [`Agentic-MakeMeLearn/deployment/docker/README.md`](Agentic-MakeMeLearn/deployment/docker/README.md) : déploiement Docker
- [`Mobile-MakeMeLearn/README.md`](Mobile-MakeMeLearn/README.md) : l'application Android
- [`uml/README.md`](uml/README.md) : les vues PlantUML
- [`uml/excalidraw/README.md`](uml/excalidraw/README.md) : les diagrammes de ce README

## Licence

Dépôt propriétaire. Voir [`LICENSE`](LICENSE). Toute copie, modification ou distribution sans autorisation écrite est interdite.
