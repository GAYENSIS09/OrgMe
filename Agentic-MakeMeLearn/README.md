
# Agentic-MakeMeLearn

## Plateforme d'apprentissage autonome basée sur FastAPI, DeepAgents et LangGraph

**Agentic-MakeMeLearn** est une plateforme d'intelligence artificielle agentique conçue pour créer, configurer, exécuter et superviser des agents intelligents capables d'accomplir des tâches complexes.

La plateforme repose sur une architecture modulaire qui sépare clairement :

- L'exposition des fonctionnalités via une API REST.
- La création et la configuration des agents.
- L'exécution des agents et de leurs sous-agents.
- La gestion des outils, des compétences et des ressources.
- La mémoire à court et à long terme.
- La persistance des conversations et des exécutions.
- La supervision, la sécurité et l'observabilité.

L'objectif est de construire une infrastructure extensible permettant de développer différents assistants intelligents sans avoir à reconstruire le moteur agentique pour chaque nouveau cas d'utilisation.

---

# 1. Vision architecturale

L'architecture est organisée autour de plusieurs couches indépendantes.

```text
                         CLIENTS
                            |
                            v
                    FASTAPI APPLICATION
                            |
                            v
                     API REST / SSE
                            |
                            v
                     SERVICES LAYER
                            |
             +--------------+--------------+
             |              |              |
             v              v              v
         AGENTS         CAPABILITIES     SERVICES
         FACTORY        TOOLS / SKILLS    METIER
             |              |              |
             +--------------+--------------+
                            |
                            v
                     DEEPAGENTS RUNTIME
                            |
             +--------------+--------------+
             |              |              |
             v              v              v
         SUBAGENTS       MIDDLEWARE      BACKENDS
             |              |              |
             +--------------+--------------+
                            |
                            v
                       LANGGRAPH
                            |
             +--------------+--------------+
             |              |              |
             v              v              v
         CHECKPOINT      POSTGRESQL       REDIS
             |
             v
       STOCKAGE / MEMOIRE

       OBSERVABILITE ET EVALUATION
```

## 1.1. Technologies principales

| Technologie               | Responsabilité                                             |
| ------------------------- | ----------------------------------------------------------- |
| FastAPI                   | API HTTP, authentification, endpoints et streaming          |
| DeepAgents                | Construction et orchestration des agents                    |
| LangGraph                 | Exécution des graphes, état, checkpoints et interruptions |
| LangChain                 | Abstraction des modèles, outils et messages                |
| PostgreSQL                | Persistance des données métier                            |
| pgvector                  | Recherche vectorielle et mémoire sémantique               |
| Redis                     | Cache, coordination et broker de tâches                    |
| Celery                    | Exécution des traitements asynchrones                      |
| MinIO / S3                | Stockage des fichiers et documents                          |
| SQLAlchemy                | Accès aux données relationnelles                          |
| Alembic                   | Migrations de la base de données                           |
| LangSmith / OpenTelemetry | Traçage, observabilité et évaluation                     |

---

# 2. Organisation générale du projet

```text
Agentic-MakeMeLearn/
│
├── app/
│   ├── main.py
│   │
│   ├── core/
│   ├── api/
│   ├── agents/
│   ├── capabilities/
│   ├── backends/
│   ├── models/
│   ├── services/
│   ├── repositories/
│   ├── db/
│   ├── workers/
│   └── observability/
│
├── resources/
│   ├── skills/
│   ├── memories/
│   └── templates/
│
├── storage/
│
├── tests/
│   ├── unit/
│   ├── integration/
│   ├── agents/
│   ├── backends/
│   ├── security/
│   └── api/
│
├── migrations/
│
├── deployment/
│   ├── docker/
│   ├── kubernetes/
│   └── monitoring/
│
├── pyproject.toml
├── .env.example
├── Dockerfile
├── docker-compose.yml
└── README.md
```

---

# 3. Responsabilités des dossiers

## 3.1. `app/` — Cœur de l'application

Ce dossier contient tout le code source de la plateforme.

Il regroupe les composants applicatifs, les agents, les services, les interfaces API et les mécanismes de persistance.

Il ne doit pas contenir les fichiers de données utilisateur, les fichiers temporaires ou les configurations propres à un environnement de production.

## 3.2. `app/core/` — Configuration et infrastructure transversale

Ce dossier contient les mécanismes fondamentaux partagés par toute l'application.

Responsabilités :

- Chargement et validation de la configuration.
- Gestion des variables d'environnement.
- Configuration des logs.
- Gestion des exceptions globales.
- Authentification et sécurité communes.
- Gestion du cycle de vie de l'application.
- Dépendances partagées de FastAPI.

Fichiers :

| Fichier             | Responsabilité                                    |
| ------------------- | -------------------------------------------------- |
| `config.py`       | Configuration centralisée avec Pydantic Settings  |
| `security.py`     | JWT, authentification et mécanismes de sécurité |
| `exceptions.py`   | Exceptions personnalisées                         |
| `logging.py`      | Configuration des logs                             |
| `lifespan.py`     | Initialisation et arrêt des ressources            |
| `dependencies.py` | Dépendances communes de l'application             |

Ce dossier ne doit pas contenir la logique métier des agents.

## 3.3. `app/api/` — Couche d'exposition HTTP

Cette couche permet aux clients externes de communiquer avec la plateforme.

Elle expose les fonctionnalités sous forme d'API REST et de flux temps réel.

Organisation :

```text
api/
└── v1/
    ├── router.py
    ├── dependencies.py
    └── endpoints/
        ├── agents.py
        ├── conversations.py
        ├── runs.py
        ├── tasks.py
        ├── approvals.py
        ├── files.py
        ├── memories.py
        ├── skills.py
        ├── tools.py
        └── events.py
```

Responsabilités des endpoints :

| Endpoint             | Fonction                                       |
| -------------------- | ---------------------------------------------- |
| `agents.py`        | Créer, consulter et configurer les agents     |
| `conversations.py` | Gérer les conversations                       |
| `runs.py`          | Démarrer et consulter les exécutions         |
| `tasks.py`         | Gérer les tâches confiées aux agents        |
| `approvals.py`     | Gérer les demandes de validation humaine      |
| `files.py`         | Téléverser, consulter et gérer les fichiers |
| `memories.py`      | Consulter et gérer les mémoires              |
| `skills.py`        | Gérer les compétences disponibles            |
| `tools.py`         | Consulter les outils accessibles               |
| `events.py`        | Exposer les événements et flux d'exécution  |

Les endpoints doivent rester légers : ils valident les requêtes, vérifient les autorisations et délèguent le travail aux services.

Ils ne doivent pas construire directement les agents ni exécuter toute la logique métier.

## 3.4. `app/agents/` — Architecture des agents intelligents

C'est l'un des dossiers les plus importants du projet.

Il contient la logique de création, de configuration, d'orchestration et d'exécution des agents.

### `agents/factory/`

Responsable de la construction des agents.

Il rassemble :

- La configuration des agents.
- Les profils d'agents.
- La sélection du modèle.
- La sélection des outils.
- L'association des compétences.
- La configuration des backends.
- L'intégration des middleware.
- La validation des configurations.

Le factory doit utiliser les API de DeepAgents plutôt que réimplémenter son moteur interne.

### `agents/registry/`

Responsable de l'enregistrement et de la découverte des agents.

Il permet de :

- Enregistrer les types d'agents disponibles.
- Retrouver un agent par son identifiant.
- Charger des définitions d'agents.
- Gérer les profils et versions.

### `agents/runtime/`

Responsable de l'exécution des agents.

| Fichier             | Responsabilité                         |
| ------------------- | --------------------------------------- |
| `runner.py`       | Point d'entrée de l'exécution         |
| `streaming.py`    | Diffusion des événements et réponses |
| `execution.py`    | Gestion du cycle d'exécution           |
| `interrupts.py`   | Gestion des interruptions               |
| `resume.py`       | Reprise après interruption             |
| `cancellation.py` | Annulation des exécutions              |

Cette couche s'appuie sur le runtime de DeepAgents et LangGraph.

Elle ne doit pas recréer un moteur d'orchestration parallèle.

### `agents/supervisors/`

Contient les agents superviseurs.

Un superviseur reçoit une demande, l'analyse et décide comment répartir le travail entre plusieurs sous-agents.

Profils réellement enregistrés dans `app/agents/supervisors/profiles.py` :

- `general` : conversation et accusé réception.
- `document_analyst` : analyse de documents.
- `learning_designer` : génération de roadmap.
- `planner` : planification et rappels.
- `supervisor` : coordination et outils sensibles.

`research` et `coding` restent des objectifs architecturaux : aucun superviseur correspondant n'est enregistré.

### `agents/subagents/`

Contient les agents spécialisés déclarés dans `app/agents/subagents/specs.py`.

| Agent               | Responsabilité                  | État |
| ------------------- | ------------------------------- | ---- |
| `document_analyst`  | Analyse de documents            | déclaratif |
| `learning_designer` | Génération de parcours          | déclaratif |
| `planner`           | Planification des activités     | déclaratif |
| `reviewer`          | Contrôle qualité                | déclaratif |

`researcher.py` et `coder.py` ne sont pas implémentés : aucun outil de recherche web ou d'exécution de code n'est exposé. Les sous-agents sont construits et orchestrés via les mécanismes prévus par DeepAgents.

### `agents/middleware/`

Contient les middleware appliqués aux agents.

Ils permettent d'ajouter des comportements transversaux :

- Journalisation.
- Contrôle de sécurité.
- Limitation des coûts.
- Audit.
- Gestion des erreurs.
- Retry.
- Contrôle des appels aux outils.

### `agents/prompts/`

Contient les prompts système et les instructions réutilisables des agents.

### `agents/schemas/`

Contient les schémas de données propres aux agents : configurations, états, entrées et sorties structurées.

---

## 3.5. `app/capabilities/` — Capacités fonctionnelles des agents

Ce dossier regroupe les capacités que les agents peuvent utiliser.

Il permet de séparer les fonctionnalités agentiques de leur orchestration.

| Dossier                 | Responsabilité                                                 |
| ----------------------- | --------------------------------------------------------------- |
| `planning/`           | Planification et décomposition des tâches                     |
| `filesystem/`         | Opérations sur les fichiers                                    |
| `memory/`             | Gestion de la mémoire                                          |
| `skills/`             | Chargement et utilisation des compétences                      |
| `tools/`              | Outils applicatifs                                              |
| `mcp/`                | Connexion aux serveurs Model Context Protocol                   |
| `sandbox/`            | Exécution isolée de code                                      |
| `interpreter/`        | Interprétation et exécution de code                           |
| `permissions/`        | Gestion des permissions                                         |
| `human_in_the_loop/`  | Validation humaine                                              |
| `context_management/` | Gestion de la fenêtre de contexte                              |
| `multimodal/`         | Traitement des images, documents et autres contenus multimodaux |
| `structured_output/`  | Sorties structurées et validation                              |

**Principe important :** ces dossiers contiennent les adaptations et intégrations propres à la plateforme. Les fonctionnalités déjà fournies par DeepAgents doivent être utilisées directement lorsque cela est possible.

---

## 3.6. `app/backends/` — Couche de persistance des ressources agentiques

Les backends définissent comment les agents accèdent à leurs fichiers, états et ressources persistantes.

Ils doivent être distingués de la base de données métier.

| Fichier                   | Responsabilité                                              |
| ------------------------- | ------------------------------------------------------------ |
| `state_backend.py`      | Accès aux fichiers liés à l'état d'une exécution        |
| `store_backend.py`      | Accès aux données persistantes entre plusieurs exécutions |
| `filesystem_backend.py` | Accès à un système de fichiers                            |
| `composite_backend.py`  | Combinaison de plusieurs backends                            |
| `sandbox_backend.py`    | Accès aux ressources dans un environnement isolé           |
| `s3_backend.py`         | Adaptation du stockage objet S3/MinIO                        |
| `custom_backend.py`     | Backends personnalisés                                      |
| `factory.py`            | Sélection et construction des backends                      |

### Différence entre StateBackend et StoreBackend

- **StateBackend :** permet de manipuler des ressources liées à l'état d'une exécution ou d'un thread.
- **StoreBackend :** permet de conserver des données qui doivent être accessibles au-delà d'une seule conversation ou exécution.

Le système de fichiers virtuel de l'agent ne doit pas être confondu avec le stockage physique des fichiers de la plateforme.

Un backend S3 personnalisé doit respecter les interfaces attendues par DeepAgents.

---

## 3.7. `app/models/` — Gestion des modèles de langage

Ce dossier centralise la configuration et la sélection des LLM.

Responsabilités :

- Configuration des fournisseurs.
- Instanciation des modèles.
- Routage vers différents modèles.
- Gestion des modèles de secours.
- Paramétrage des températures et limites de tokens.
- Gestion des profils de modèles.

| Fichier          | Responsabilité                 |
| ---------------- | ------------------------------- |
| `providers.py` | Déclaration des fournisseurs   |
| `factory.py`   | Construction des modèles       |
| `routing.py`   | Sélection dynamique du modèle |
| `fallbacks.py` | Stratégies de secours          |

Cette architecture permet d'utiliser plusieurs fournisseurs sans modifier la logique des agents.

### Registre et routage effectif

`providers.py` contient le catalogue vérifié (aucun appel réseau au démarrage) :

| Fournisseur | Variable d'environnement | Modèles exposés |
| ----------- | ------------------------ | --------------- |
| Gemini | `GEMINI_API_KEY` | `gemini-3.6-flash`, `gemini-3.5-flash` (vision) |
| Groq | `GROQ_API_KEY` | `openai/gpt-oss-120b`, `openai/gpt-oss-20b` |
| NVIDIA | `NVIDIA_API_KEY` | `nvidia/nemotron-3-super-120b-a12b` |
| OpenRouter | `OPENROUTER_API_KEY` | `meta-llama/llama-3.3-70b-instruct`, `openai/gpt-4o-mini` (vision) |
| Cloudflare | `CLOUDFLARE_API_KEY` + `CLOUDFLARE_ACCOUNT_ID` | `@cf/google/gemma-4-26b-a4b-it` |
| OpenAI | `OPENAI_API_KEY` | `gpt-4o-mini` (vision), `whisper-1` (transcription) |

Les modèles signalés comme indisponibles ou trop lents sur les API réelles
(`qwen3.6-27b`, `compound-mini`, `nemotron-3-ULTRA-550b`, `claude-3.5-sonnet`,
`llama-3.3-70b` chez Cloudflare) sont volontairement absents du registre.

Le routeur (`routing.py`) choisit un candidat selon :

1. la capacité demandée (`tools`, `vision`, `transcription`) ;
2. la disponibilité effective d'une clé et d'un endpoint utilisable ;
3. le fournisseur/modèle préféré (`MODEL_PROVIDER`, `MODEL_NAME`, `VISION_MODEL`,
   `TRANSCRIPTION_MODEL`) ;
4. la latence, la fiabilité, puis l'ordre de déclaration du catalogue.

`fallbacks.py` met en quarantaine les fournisseurs en échec (401/403, 429,
timeout, erreur serveur) avec un délai adapté ; `call_with_fallback` essaie
alors le fournisseur suivant sans retenter un autre modèle du même fournisseur
quand une alternative existe. Les agents reçoivent en plus le middleware
LangChain `ModelFallbackMiddleware`. Sans aucune clé, la factory retourne un
`OfflineChatModel` déterministe : les tests et le développement restent
entièrement hors ligne. Aucun fichier `.env` n'est lu.

---

## 3.8. `app/services/` — Logique métier de la plateforme

Les services constituent la couche qui coordonne les opérations métier.

Ils sont appelés par les endpoints et utilisent les agents, repositories, backends et autres composants.

| Service                     | Responsabilité                  |
| --------------------------- | -------------------------------- |
| `agent_service.py`        | Création et gestion des agents  |
| `conversation_service.py` | Gestion des conversations        |
| `execution_service.py`    | Pilotage des exécutions         |
| `approval_service.py`     | Gestion des validations humaines |
| `memory_service.py`       | Gestion des mémoires            |
| `file_service.py`         | Gestion des fichiers             |
| `skill_service.py`        | Gestion des compétences         |

Exemple de flux :

1. Le client envoie une requête à l'API.
2. L'endpoint vérifie les données et les autorisations.
3. Le service métier traite la demande.
4. Le service sollicite le factory ou le runtime de l'agent.
5. L'agent effectue son travail.
6. Les résultats sont persistés.
7. Le service retourne la réponse à l'API.

Les services ne doivent pas contenir directement les requêtes SQL détaillées.

### Formats de fichiers pris en charge

L'upload accepte plusieurs familles, validées par extension **et** par signature de contenu :

| Famille | Extensions | Analyse |
| ------- | ---------- | ------- |
| PDF | `.pdf` | Extraction locale (PyMuPDF) |
| Texte / code | `.txt`, `.md`, `.csv`, `.json`, `.yaml`, `.xml`, `.py`, `.ts`, … | Décodage local |
| Web / documents | `.html`, `.docx`, `.xlsx`, `.epub` | Extraction locale (BeautifulSoup, python-docx, openpyxl) |
| Images | `.png`, `.jpg`, `.webp`, `.gif`, … | Vision d'un modèle frontière |
| Audio | `.mp3`, `.wav`, `.m4a`, `.ogg`, `.flac`, `.aac` | Transcription d'un modèle frontière |
| Vidéo | `.mp4`, `.mov`, `.webm`, `.mkv` | Extraction audio (ffmpeg) puis transcription |

L'upload ne crée qu'un `Resource` et un événement `DOCUMENT_UPLOADED`. L'analyse,
déclenchée ensuite par l'outbox, ajoute les segments et émet `DOCUMENT_ANALYZED`.
Sans `OPENAI_API_KEY`, les formats multimédias retournent une analyse
`metadata_only` avec un avertissement explicite plutôt qu'un échec silencieux.

---

## 3.9. `app/repositories/` — Accès aux données métier

Les repositories encapsulent les opérations de lecture et d'écriture dans les bases de données.

Exemples :

- `agent_repository.py`
- `conversation_repository.py`
- `run_repository.py`
- `task_repository.py`
- `approval_repository.py`
- `file_repository.py`
- `memory_repository.py`

Ils isolent la logique métier des détails techniques de SQLAlchemy.

Un service demande une opération à un repository sans avoir besoin de connaître les détails de la requête SQL.

---

## 3.10. `app/db/` — Infrastructure de base de données

Ce dossier contient la configuration de la base relationnelle.

| Fichier / dossier | Responsabilité                   |
| ----------------- | --------------------------------- |
| `session.py`    | Création des sessions SQLAlchemy |
| `base.py`       | Base déclarative des modèles    |
| `models/`       | Modèles relationnels             |

Les modèles représentent les entités métier : utilisateurs, agents, conversations, exécutions, tâches, validations et fichiers.

Les migrations sont gérées par Alembic dans le dossier `migrations/`.

Les checkpoints LangGraph peuvent utiliser leur propre mécanisme de persistance PostgreSQL, distinct des tables métier.

---

## 3.11. `app/workers/` — Traitements asynchrones

Ce dossier contient les traitements exécutés en arrière-plan.

Il s'appuie principalement sur Celery et Redis.

Responsabilités :

- Exécutions longues.
- Traitements documentaires.
- Indexation de documents.
- Tâches planifiées.
- Traitements différés.
- Opérations nécessitant plusieurs minutes ou heures.

| Fichier           | Responsabilité                      |
| ----------------- | ------------------------------------ |
| `celery_app.py` | Configuration de Celery              |
| `tasks.py`      | Déclaration des tâches asynchrones |
| `schedules.py`  | Définition des tâches périodiques |

Une tâche longue ne doit pas bloquer inutilement une requête HTTP.

L'API peut retourner un identifiant d'exécution que le client utilisera pour suivre son avancement.

---

## 3.12. `app/observability/` — Supervision et qualité

Ce dossier regroupe les mécanismes de surveillance et d'évaluation.

| Fichier           | Responsabilité                       |
| ----------------- | ------------------------------------- |
| `tracing.py`    | Traçage des exécutions              |
| `metrics.py`    | Collecte des métriques               |
| `evaluation.py` | Évaluation de la qualité des agents |
| `callbacks.py`  | Callbacks d'observation               |
| `audit.py`      | Journalisation des actions sensibles  |

Les informations importantes à suivre comprennent :

- Le temps d'exécution.
- Le nombre d'appels aux modèles.
- Le nombre de tokens consommés.
- Les coûts estimés.
- Les erreurs.
- Les appels aux outils.
- Les interruptions.
- Les résultats des évaluations.

---

# 4. Dossier `resources/` — Ressources utilisées par les agents

Ce dossier contient les ressources déclaratives et les contenus réutilisables.

## `resources/skills/`

Contient les compétences des agents.

Chaque compétence est décrite dans un fichier `SKILL.md`.

Exemple :

```text
resources/skills/
├── research/
│   └── SKILL.md
├── coding/
│   └── SKILL.md
└── document-analysis/
    └── SKILL.md
```

Une compétence décrit :

- Son objectif.
- Les situations dans lesquelles elle doit être utilisée.
- Les instructions à suivre.
- Les ressources complémentaires.
- Les limites de son utilisation.

Le chargement et l'application de ces compétences doivent respecter le format et les conventions de DeepAgents.

## `resources/memories/`

Contient les instructions ou ressources de mémoire partagées, par exemple `AGENTS.md`.

Les mémoires spécifiques aux utilisateurs doivent être isolées et stockées dans un backend persistant adapté.

## `resources/templates/`

Contient les modèles réutilisables :

- Templates de prompts.
- Templates de rapports.
- Modèles de configuration d'agents.
- Modèles de documents.

---

# 5. Dossier `storage/` — Stockage des fichiers

Ce dossier est destiné au stockage local de développement ou aux fichiers temporaires.

Il peut contenir :

- Documents importés.
- Fichiers générés.
- Résultats intermédiaires.
- Exports.
- Fichiers temporaires.

En production, il est préférable d'utiliser MinIO ou un stockage compatible S3.

Les fichiers doivent être isolés par utilisateur ou par espace de travail.

Ce dossier ne doit pas être utilisé comme unique mécanisme de persistance des données critiques.

---

# 6. Dossier `tests/` — Tests et validation

Les tests garantissent la fiabilité des différents composants.

| Dossier          | Objectif                                   |
| ---------------- | ------------------------------------------ |
| `unit/`        | Tester les fonctions et composants isolés |
| `integration/` | Tester les interactions entre composants   |
| `agents/`      | Tester le comportement des agents          |
| `backends/`    | Tester les mécanismes de persistance      |
| `security/`    | Tester les permissions et protections      |
| `api/`         | Tester les endpoints FastAPI               |

Les tests d'agents doivent notamment vérifier :

- La capacité à choisir le bon outil.
- Le respect des instructions.
- La gestion des erreurs.
- La qualité des réponses.
- Le respect des permissions.
- La gestion des interruptions et reprises.

---

# 7. Dossier `migrations/` — Évolution du schéma de données

Ce dossier contient les migrations Alembic.

Il permet de faire évoluer progressivement les tables PostgreSQL sans perdre les données existantes.

Chaque modification importante du schéma de données doit être accompagnée d'une migration.

---

# 8. Dossier `deployment/` — Déploiement et exploitation

Ce dossier regroupe les ressources nécessaires au déploiement.

| Dossier         | Responsabilité                         |
| --------------- | --------------------------------------- |
| `docker/`     | Ressources spécifiques à Docker       |
| `kubernetes/` | Manifests et configurations Kubernetes  |
| `monitoring/` | Configuration des outils de supervision |

Il permet de séparer les configurations d'infrastructure du code applicatif.

---

# 9. Cycle de vie d'une requête agentique

Voici le parcours général d'une demande utilisateur.

```text
Utilisateur
    |
    v
FastAPI Endpoint
    |
    v
Authentification et validation
    |
    v
Conversation Service
    |
    v
Agent Service
    |
    v
Agent Factory
    |
    v
Configuration DeepAgent
    |
    +---- Modèle LLM
    |
    +---- Tools
    |
    +---- Skills
    |
    +---- Memory
    |
    +---- Backend
    |
    +---- Middleware
    |
    v
DeepAgents Runtime
    |
    v
LangGraph Execution
    |
    +---- Planning
    |
    +---- Sous-agents
    |
    +---- Appels aux outils
    |
    +---- Interruptions éventuelles
    |
    v
Persistance / Checkpoint
    |
    v
Résultat de l'exécution
    |
    v
Service métier
    |
    v
FastAPI Response / SSE
    |
    v
Utilisateur
```

---

# 10. Gestion de la mémoire et des checkpoints

La plateforme distingue plusieurs formes de persistance.

| Élément                | Utilité                                       | Stockage possible    |
| ------------------------ | ---------------------------------------------- | -------------------- |
| État d'exécution       | Conserver l'état courant d'un agent           | LangGraph checkpoint |
| Mémoire de conversation | Conserver le contexte conversationnel          | PostgreSQL / Store   |
| Mémoire long terme      | Conserver des informations entre conversations | Store / pgvector     |
| Fichiers de l'agent      | Manipuler les fichiers de travail              | DeepAgents backend   |
| Fichiers utilisateur     | Stocker les documents importés                | MinIO / S3           |
| Données métier         | Agents, utilisateurs, tâches, conversations   | PostgreSQL           |

**Point essentiel :** un `thread_id` seul ne garantit pas la persistance. Il faut configurer un checkpointer compatible avec LangGraph.

Le backend de fichiers DeepAgents et le checkpointer LangGraph ont des responsabilités différentes.

---

# 11. Gestion des validations humaines

Certaines opérations doivent être validées par un utilisateur avant leur exécution.

Exemples :

- Envoi d'un email.
- Suppression d'un fichier.
- Modification de données sensibles.
- Exécution d'une action externe.
- Publication d'un contenu.

Le mécanisme général est le suivant :

1. L'agent demande une action nécessitant une validation.
2. L'exécution est interrompue avec un mécanisme d'interruption compatible LangGraph.
3. L'état est sauvegardé dans un checkpoint.
4. L'API expose une demande de validation.
5. L'utilisateur approuve, modifie ou rejette l'action.
6. Le backend vérifie les droits de l'utilisateur.
7. L'exécution reprend ou se termine.

La validation ne doit jamais être considérée comme une simple confirmation visuelle côté frontend : l'autorisation doit être vérifiée côté serveur.

---

# 12. Sécurité et isolation

La plateforme doit être conçue pour fonctionner avec plusieurs utilisateurs.

Principes à respecter :

- Chaque utilisateur ne peut accéder qu'à ses ressources autorisées.
- Les conversations doivent être isolées.
- Les mémoires doivent respecter les espaces de travail.
- Les fichiers doivent être isolés.
- Les outils doivent disposer de permissions explicites.
- Les opérations sensibles doivent être auditées.
- Les secrets doivent être stockés dans des variables d'environnement ou un gestionnaire de secrets.
- L'exécution de code doit être réalisée dans un environnement isolé.

Il faut éviter d'exposer directement un système de fichiers local ou un shell sans isolation à des agents exécutés en environnement multi-utilisateur.

---

# 13. Principes de conception

Le projet suit les principes suivants :

1. **Modularité :** chaque dossier possède une responsabilité clairement définie.
2. **Séparation des responsabilités :** API, services, agents, repositories et backends restent distincts.
3. **Réutilisation :** les capacités communes sont réutilisées par plusieurs agents.
4. **Extensibilité :** de nouveaux agents, outils et compétences peuvent être ajoutés sans réécrire le moteur.
5. **Sécurité :** les accès aux données et aux outils sont contrôlés.
6. **Persistance :** les conversations et exécutions importantes peuvent être restaurées.
7. **Observabilité :** les exécutions sont traçables et évaluables.
8. **Compatibilité avec DeepAgents :** les mécanismes natifs du framework sont privilégiés plutôt que réimplémentés.

---

# 14. Ordre recommandé de développement

Pour éviter de construire trop de composants simultanément, le développement peut être organisé en étapes.

| Phase | Composants à développer                |
| ----- | ---------------------------------------- |
| 1     | Configuration, FastAPI, base de données |
| 2     | Premier agent DeepAgents fonctionnel     |
| 3     | Agent Factory et Registry                |
| 4     | Tools, Skills et Backends                |
| 5     | Conversations et persistance LangGraph   |
| 6     | Streaming et suivi des exécutions       |
| 7     | Sous-agents et superviseurs              |
| 8     | Mémoire à long terme                   |
| 9     | Human-in-the-loop et permissions         |
| 10    | Workers asynchrones                      |
| 11    | Observabilité et évaluation            |
| 12    | Isolation, sécurité et déploiement    |

Il est préférable de valider chaque phase avec des tests avant de passer à la suivante.

---

# 15. Commandes de développement

Créer un environnement virtuel :

```powershell
uv venv
```

Installer les dépendances :

```powershell
uv sync --extra dev
```

Lancer l'API :

```powershell
uv run uvicorn app.main:app --reload
```

### Démarrage local avec PostgreSQL (application mobile)

Le serveur ne lit pas `.env` lui-même : il faut injecter la configuration. Le
script `scripts/dev_api.py` charge `.env`, exige une URL PostgreSQL, applique
les migrations, active le login de développement (`OIDC_DEV_LOGIN=true`) et
écoute sur `127.0.0.1:8000`. PostgreSQL et Redis doivent être démarrés avant
l'API. Sous Windows, Redis peut être installé en natif avec Memurai (API Redis
7) ou dans WSL2. Configure Memurai sur le port `6380` pour le séparer de tout
ancien Redis éventuellement installé sur `6379`, puis vérifie qu'il répond :

```powershell
memurai-cli.exe -p 6380 ping
```

La réponse attendue est `PONG`. Configure ensuite `REDIS_URL=redis://localhost:6380/0`
dans `.env`, puis démarre l'API :

```powershell
.\venv\Scripts\python.exe scripts\dev_api.py
```

Dans un second terminal, démarrer le worker Celery pour exécuter les runs
agents. Ce lanceur charge également les clés des fournisseurs depuis `.env`.
La variable TAVILY_API_KEY active la recherche Web des agents. La génération
d'un roadmap exige des résultats Tavily et associe les sources pertinentes à
chaque activité pour les consulter dans l'application mobile :

```powershell
.\venv\Scripts\python.exe scripts\dev_worker.py
```

L'émulateur Android joint cette instance via `http://10.0.2.2:8000/`. L'écran de
connexion propose alors l'email et le nom (aucun mot de passe) ; le vrai flux
OIDC/PKCE s'active en renseignant `OIDC_ENABLED=true` et les variables
`OIDC_ISSUER`, `OIDC_CLIENT_ID`, `OIDC_REDIRECT_URI`. Le login de développement
est toujours ignoré en production.

### Déploiement Docker Compose

Le déploiement Compose gère PostgreSQL/pgvector, Redis, les migrations, l'API,
le worker et Celery Beat. Pour configurer les secrets, démarrer ou mettre à
jour l'application, suivre le [guide Docker Compose](deployment/docker/README.md).

```powershell
if (-not (Test-Path .env)) { Copy-Item .env.docker.example .env }
docker compose up -d --build
```

Exécuter les tests :

```powershell
docker compose exec postgres createdb -U postgres agentic_test
docker compose exec postgres createdb -U postgres agentic_migration_test
$env:TEST_DATABASE_URL="postgresql+asyncpg://postgres:VOTRE_POSTGRES_PASSWORD@localhost:5432/agentic_test"
$env:MIGRATION_TEST_DATABASE_URL="postgresql+asyncpg://postgres:VOTRE_POSTGRES_PASSWORD@localhost:5432/agentic_migration_test"
uv run pytest
```

Ces URL doivent désigner deux bases PostgreSQL dédiées aux tests. La suite
réinitialise les tables de `TEST_DATABASE_URL`; le test Alembic fait évoluer
`MIGRATION_TEST_DATABASE_URL` jusqu'au début puis annule ses migrations.
Remplacer `VOTRE_POSTGRES_PASSWORD` par la valeur de `POSTGRES_PASSWORD` dans
`.env` (le mot de passe généré par `openssl rand -hex 32` convient tel quel).

Accéder à la documentation interactive :

```text
http://127.0.0.1:8000/docs
```

---

# 16. Intégration calendrier externe (optionnelle, par utilisateur)

Chaque utilisateur peut connecter son propre Google Calendar ou Outlook sans qu'aucune clé OAuth ne soit lue depuis `.env` ou partagée entre comptes :

1. `PUT /api/v1/calendar/connections/credentials` enregistre son `client_id`, éventuellement son `client_secret`, son `redirect_uri` et, pour Microsoft, son `tenant`. Le secret est facultatif : un client public peut utiliser PKCE.
2. `POST /api/v1/calendar/connections/connect` retourne l'URL d'autorisation avec `state` et `code_challenge` S256.
3. `POST /api/v1/calendar/connections/callback` échange le code et stocke les tokens chiffrés en base.
4. `POST /api/v1/calendar/connections/{provider}/sync?start=...&end=...` synchronise dans les deux sens.

Les identifiants OAuth, l'URI de redirection, le tenant et les tokens sont propres à l'utilisateur et chiffrés au repos. Ils ne sont jamais exposés dans les réponses API. La synchronisation est bidirectionnelle par défaut (`sync_direction=bidirectional`) :

- les événements distants sont importés avec un `external_id` stable ;
- les modifications locales sont poussées vers le provider ;
- une suppression distante annule l'événement local sans le supprimer définitivement ;
- une annulation locale supprime l'événement distant ;
- en cas de conflit, la modification locale est conservée et compteur `conflicts` est incrémenté.

`sync_direction` peut aussi être `import_only` ou `export_only`. Les créneaux `FIXED`/`LOCKED` ne sont jamais modifiés. La migration Alembic associée est `c3d4e5f6a7b8` (dépend de `b7e4d2c1a9f0`).

---

# 17. État et limites de cette architecture

Cette organisation constitue une architecture cible et un découpage des responsabilités. La présence d'un dossier ou d'un fichier dans le projet ne signifie pas que sa fonctionnalité est déjà implémentée.

### État observable au 30 novembre 2026

| Capacité | État | Preuve |
| --- | --- | --- |
| API REST, base, migrations, isolation utilisateur | implémentée | `app/api/v1/router.py`, `migrations/versions/` |
| Agents DeepAgents, outils et permissions | implémentée | `app/agents/factory/builder.py`, `app/capabilities/` |
| Mémoire long terme durable | implémentée | `app/db/models/memory.py`, `app/services/memory_service.py` |
| HITL fail-closed et checkpointer durable en production | implémentée | `app/agents/runtime/interrupts.py`, `app/agents/runtime/checkpointer.py` |
| Streaming SSE, annulation, audit persistant, évaluation | implémentée | `app/agents/runtime/events.py`, `app/services/evaluation_service.py` |
| Skills chargés depuis `SKILL.md` | implémentée | `app/capabilities/skills/loader.py` |
| Aucun repli déterministe : chat, roadmap, motivation, OCR | implémentée | `app/models/factory.py`, `app/services/learning_design.py`, `app/services/notification_service.py`, `app/services/multimodal_analyzer.py` |
| Pédagogie générée par LLM | implémentée | `app/services/learning_design.py`, `app/services/learning_designer_service.py` |
| Recherche web, exécution de code | non implémentée | aucun outil ni profil correspondant |
| Mémoire sémantique (embeddings), MCP, sandbox, interpréteur | non implémentée | aucun module source correspondant |
| Validation live des modèles externes | non vérifiée | `scripts/check_providers.py` nécessite des clés explicites |

En production, l'absence de clé de provider produit désormais une erreur `503 model_unavailable` au lieu d'une réponse simulée. Les seules parties encore déterministes sont des invariants de sécurité ou d'intégrité : vérification HITL fail-closed, preuve d'exécution des outils, idempotence et scores calculés à partir de données persistées.

Les signatures et versions des API DeepAgents, LangGraph et LangChain doivent être vérifiées au moment de l'implémentation.

**Objectif final :** disposer d'une plateforme agentique robuste, évolutive et multi-utilisateur, capable de construire et d'orchestrer des agents spécialisés, de gérer leurs outils et leurs mémoires, de suivre leurs exécutions et de garantir la sécurité de leurs opérations.
