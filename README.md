<div align="center">
  <img src="Mobile-MakeMeLearn/app/src/main/res/mipmap-xxxhdpi/ic_launcher_round.png" alt="Logo OrgMe" width="128" />
  <h1>OrgMe</h1>
  <p><strong>Dis ce que tu veux apprendre.<br />OrgMe construit ton chemin, trouve tes ressources et t'accompagne jusqu'au bout.</strong></p>
  <p>
    <img alt="FastAPI" src="https://img.shields.io/badge/FastAPI-API-009688?style=flat-square&logo=fastapi&logoColor=white" />
    <img alt="DeepAgents" src="https://img.shields.io/badge/DeepAgents-orchestration-B0491E?style=flat-square" />
    <img alt="LangGraph" src="https://img.shields.io/badge/LangGraph-stateful_runtime-47634E?style=flat-square" />
    <img alt="PostgreSQL" src="https://img.shields.io/badge/PostgreSQL-pgvector-4169E1?style=flat-square&logo=postgresql&logoColor=white" />
    <img alt="Redis" src="https://img.shields.io/badge/Redis-Celery-DC382D?style=flat-square&logo=redis&logoColor=white" />
    <img alt="Android" src="https://img.shields.io/badge/Android-Jetpack_Compose-3DDC84?style=flat-square&logo=android&logoColor=white" />
  </p>
</div>

> **Contrat de lecture.** Ce README n'est pas un catalogue de fonctionnalités. Il suit la même démarche que les guides d'architecture qui ont nourri le projet : **le problème d'abord, le modèle mental ensuite, le diagramme pour montrer, l'implémentation pour prouver, les limites pour rester honnête**. Le texte explique ; les diagrammes montrent. Chaque vue de conception a une source éditable et un rendu SVG.

---

<a id="sommaire"></a>
## Sommaire

- [1. Le produit](#produit)
- [2. L'idée à retenir](#idee)
- [3. Comment lire ce README](#lecture)
- [4. Architecture en un coup d'œil](#architecture)
- [5. Le domaine](#domaine)
- [6. Les parcours qui comptent](#parcours)
- [7. Le backend](#backend)
- [8. L'application mobile](#mobile)
- [9. Identité visuelle](#identite)
- [10. Stack technique](#stack)
- [11. Structure du dépôt](#structure)
- [12. Démarrage rapide](#demarrage)
- [13. Configuration](#configuration)
- [14. Surface API](#api)
- [15. Qualité, sécurité et limites](#qualite)
- [16. Documentation](#documentation)
- [17. Licence](#licence)

---

<a id="produit"></a>
## 1. Le produit

### Le problème

Un autodidacte ne manque pas de contenu. Il manque de **chemin** : savoir quoi apprendre ensuite, dans quel ordre, avec quelles ressources, à quel rythme, et quoi faire quand la semaine déraille.

Les outils classiques répondent à côté :

- un gestionnaire de tâches sait découper, mais ne sait pas concevoir un parcours d'apprentissage ;
- une plateforme de cours sait diffuser, mais ne s'adapte pas à ton temps réel ;
- un chatbot sait conseiller, mais oublie ce que tu as déjà fait et ne tient pas ton planning.

### La promesse

**OrgMe transforme un objectif exprimé en langage naturel en un parcours vivant : chapitres, prérequis, ressources, séances planifiées, suivi de maîtrise et replanification.**

Le planning n'est pas le produit. C'est la **forme visible** d'un parcours qui se construit, se vérifie et s'ajuste. C'est pour cela qu'OrgMe est décrit ici comme un **compagnon d'apprentissage agentique**, pas comme un agenda amélioré.

| Ce qu'OrgMe n'est pas | Ce qu'OrgMe est |
|---|---|
| Un calendrier où l'on saisit des cours à la main | Un agenda qui construit le parcours et les séances à partir d'un objectif |
| Un chatbot généraliste | Un système multi-agent spécialisé dans l'apprentissage, la planification et la récupération |
| Une liste de liens | Un chemin avec des ressources datées, sourcées et remplaçables |
| Un plan figé | Un plan qui se replanifie quand la vie réelle change |
| Une boîte noire | Un système qui montre ses décisions, ses sources et ses validations |

### La boucle produit

Le texte explique la boucle ; le diagramme la montre.

```mermaid
%%{init: {'theme': 'base', 'themeVariables': {'primaryColor': '#EDE3D2', 'primaryTextColor': '#191512', 'primaryBorderColor': '#B0491E', 'lineColor': '#5A5147', 'secondaryColor': '#C9D8CC', 'tertiaryColor': '#E7C7B3', 'background': '#F7F1E7', 'fontFamily': 'Trebuchet MS'}}}%%
flowchart LR
    A["1. Dire<br/>un objectif"] --> B["2. Cartographier<br/>chapitres et prérequis"]
    B --> C["3. Sourcer<br/>ressources vérifiées"]
    C --> D["4. Planifier<br/>des créneaux réalistes"]
    D --> E["5. Accompagner<br/>rappels, notes, quiz"]
    E --> F{"Le plan tient ?"}
    F -- oui --> E
    F -- non --> G["6. Replanifier<br/>alléger, redistribuer"]
    G --> D
```

**Exemple concret.** « Je veux apprendre le deep learning, j'ai 10 h par semaine, je connais Python. » OrgMe ne répond pas par une page de conseils. Il produit une roadmap, associe des ressources aux chapitres, place les séances dans les créneaux disponibles, puis suit l'avancement. Si trois séances sautent, il ne culpabilise pas : il propose un plan de rattrapage et un mode survie.

### Pour qui

| Profil | Besoin principal | Ce qu'OrgMe apporte |
|---|---|---|
| Autodidacte | Savoir quoi apprendre ensuite | Un parcours ordonné, des ressources et un rythme tenable |
| Étudiant | Tenir un semestre chargé | Un planning qui absorbe les imprévus |
| Reconversion | Prouver la maîtrise | Des traces de progression et des vérifications |
| Mentor / enseignant | Suivre plusieurs apprenants | Des parcours partageables et une lecture claire de la progression |

---

<a id="idee"></a>
## 2. L'idée à retenir

> **Le plan n'est pas le produit. Le chemin qui s'adapte est le produit.**

Cette phrase a une conséquence architecturale immédiate : **tout ce qui doit rester vrai ne peut pas être confié au modèle**.

Un LLM est excellent pour proposer une décomposition, reformuler un objectif, choisir une ressource ou expliquer une notion. Il est mauvais pour garantir qu'un créneau n'a pas été déplacé deux fois, qu'un accès appartient bien à l'utilisateur, ou qu'une action sensible a été approuvée. OrgMe sépare donc systématiquement deux mondes :

| Monde probabiliste | Monde déterministe |
|---|---|
| Proposer un découpage de chapitre | Valider le schéma et les prérequis |
| Suggérer une ressource | Vérifier l'URL, la date, la source et la permission |
| Rédiger un message de motivation | Respecter les heures calmes et les préférences |
| Proposer un nouvel ordre de séances | Persister la révision et détecter les conflits |
| Demander une action | Exiger une validation humaine et vérifier les droits côté serveur |

C'est la frontière centrale du système. Elle apparaît partout dans ce README : dans le runtime des agents, dans les services métier, dans les checkpoints, dans le HITL et dans les tests.

**Règle pratique :** si une décision doit être expliquée, auditée ou annulée, elle appartient au côté déterministe. Si elle doit être créative, contextuelle ou pédagogique, elle peut appartenir au côté probabiliste — mais elle doit être validée avant de produire un effet durable.

---

<a id="lecture"></a>
## 3. Comment lire ce README

Ce document reprend la méthode des guides d'architecture qui ont nourri le projet :

```text
Problème → Intuition → Concept → Modèle mental → Diagramme
        → Exemple → Implémentation → Trade-offs → Limites
```

Deux règles rendent la lecture vérifiable :

1. **Le texte explique, les diagrammes montrent.** Un diagramme ne remplace pas une explication ; il fixe une idée.
2. **Un diagramme = une idée.** Les vues détaillées vivent dans [`uml/`](uml/README.md), avec une source PlantUML et un rendu SVG.

### Sources et rendus

Les diagrammes de ce README sont de deux familles :

| Famille | Source | Rendu | Usage |
|---|---|---|---|
| Diagrammes produit et architecture | blocs Mermaid dans ce README | rendu natif GitHub | expliquer une intention |
| Diagrammes de conception | [`uml/unified/`](uml/unified) (`.wsd`) | [`uml/render/unified/`](uml/render/unified) (`.svg`, `.png`) | figer le domaine, les composants et les séquences |

Les vues de conception sont générées avec PlantUML. Elles ne s'éditent pas à la main : on modifie la source `.wsd`, puis on régénère le rendu.

<details>
<summary><strong>Voir l'index des 17 vues de conception</strong></summary>

| Vue | Source | Rendu SVG |
|---|---|---|
| Cas d'utilisation — cœur | `unified/UseCases-v4-coeur.wsd` | `render/unified/UseCases-v4-coeur.svg` |
| Cas d'utilisation — accès | `unified/UseCases-v4-acces.wsd` | `render/unified/UseCases-v4-acces.svg` |
| Cas d'utilisation — apprentissage | `unified/UseCases-v4-apprentissage.wsd` | `render/unified/UseCases-v4-apprentissage.svg` |
| Cas d'utilisation — intelligence | `unified/UseCases-v4-intelligence.wsd` | `render/unified/UseCases-v4-intelligence.svg` |
| Cas d'utilisation — social | `unified/UseCases-v4-social.wsd` | `render/unified/UseCases-v4-social.svg` |
| Classes — parcours | `unified/Classes-v4-parcours.wsd` | `render/unified/Classes-v4-parcours.svg` |
| Classes — ressources | `unified/Classes-v4-ressources.wsd` | `render/unified/Classes-v4-ressources.svg` |
| Classes — maîtrise | `unified/Classes-v4-maitrise.wsd` | `render/unified/Classes-v4-maitrise.svg` |
| Classes — agents | `unified/Classes-v4-agents.wsd` | `render/unified/Classes-v4-agents.svg` |
| Classes — continuité | `unified/Classes-v4-continuite.wsd` | `render/unified/Classes-v4-continuite.svg` |
| Classes — social | `unified/Classes-v4-social.wsd` | `render/unified/Classes-v4-social.svg` |
| Composants | `unified/Components-v4.wsd` | `render/unified/Components-v4.svg` |
| Séquence — créer un parcours | `unified/Sequence-v4-creer-parcours.wsd` | `render/unified/Sequence-v4-creer-parcours.svg` |
| Séquence — replanifier | `unified/Sequence-v4-replanifier.wsd` | `render/unified/Sequence-v4-replanifier.svg` |
| Séquence — synchronisation hors-ligne | `unified/Sequence-v4-sync-hors-ligne.wsd` | `render/unified/Sequence-v4-sync-hors-ligne.svg` |
| Séquence — recherche profonde | `unified/Sequence-v4-recherche-profonde.wsd` | `render/unified/Sequence-v4-recherche-profonde.svg` |
| État — parcours | `unified/Etat-v4-parcours.wsd` | `render/unified/Etat-v4-parcours.svg` |

</details>

---

<a id="architecture"></a>
## 4. Architecture en un coup d'œil

### Intuition

OrgMe ressemble à une application mobile avec un backend. En réalité, c'est un **système à quatre plans** :

1. **Le plan client** : l'application Android, qui rend le parcours lisible et utilisable.
2. **Le plan API** : FastAPI, qui authentifie, valide, expose et stream.
3. **Le plan d'intelligence** : DeepAgents et LangGraph, qui planifient, appellent des outils et reprennent après interruption.
4. **Le plan de données** : PostgreSQL/pgvector, Redis, les checkpoints et le stockage de fichiers.

Le point important n'est pas la liste des technologies. C'est **qui a le droit de décider quoi**. Un endpoint ne décide pas un parcours ; il déclenche un service. Un agent ne persiste pas une vérité métier ; il propose, puis le service valide. Un checkpoint ne remplace pas la base métier ; il conserve l'état d'exécution.

### Diagramme

```mermaid
%%{init: {'theme': 'base', 'themeVariables': {'primaryColor': '#EDE3D2', 'primaryTextColor': '#191512', 'primaryBorderColor': '#B0491E', 'lineColor': '#5A5147', 'secondaryColor': '#C9D8CC', 'tertiaryColor': '#E7C7B3', 'background': '#F7F1E7', 'fontFamily': 'Trebuchet MS'}}}%%
flowchart TB
    subgraph CLIENT["Plan client"]
        M["Application Android<br/>Jetpack Compose"]
    end

    subgraph API["Plan API — FastAPI"]
        R["REST /api/v1"]
        AUTH["Auth OIDC + JWT"]
        SVC["Services métier"]
    end

    subgraph AGENTS["Plan intelligence — DeepAgents / LangGraph"]
        FACTORY["Agent Factory"]
        RUNTIME["Runtime / orchestration"]
        SUB["Sous-agents"]
        HITL["Interruptions + validation humaine"]
    end

    subgraph DATA["Plan données"]
        PG[("PostgreSQL<br/>pgvector")]
        REDIS[("Redis")]
        FILES["Stockage fichiers"]
    end

    M --> R
    R --> AUTH --> SVC
    SVC --> FACTORY --> RUNTIME
    RUNTIME --> SUB
    RUNTIME --> HITL
    RUNTIME --> PG
    SVC --> PG
    SVC --> REDIS
    SVC --> FILES
```

### Les couches, et ce qu'elles possèdent

| Couche | Responsabilité | Ce qu'elle ne doit pas faire | Code principal |
|---|---|---|---|
| API | Exposer les cas d'usage, authentifier, valider les entrées | Contenir la logique métier ou du SQL détaillé | `app/api/v1/` |
| Services | Orchestrer un cas d'usage, appliquer les règles, vérifier les droits | Appeler directement un LLM sans passer par le runtime | `app/services/` |
| Repositories | Lire et écrire les données métier | Décider d'une règle produit | `app/repositories/` |
| Agents | Proposer, planifier, appeler des outils, demander une validation | Persister une vérité métier sans validation | `app/agents/` |
| Runtime | Exécuter le graphe, gérer l'état, les interruptions et la reprise | Remplacer les services métier | `app/agents/runtime/` |
| Données | Conserver les faits, les checkpoints, les fichiers, les mémoires | Devenir une boîte noire non auditée | `app/db/`, `migrations/` |

### Trade-offs

| Choix | Gain | Coût |
|---|---|---|
| Séparer API, services et agents | Testabilité, traçabilité, remplacement du modèle | Plus de fichiers et d'indirection |
| Checkpoints LangGraph + base métier | Reprise après crash, audit, HITL | Deux mécanismes de persistance à comprendre |
| Worker asynchrone | Les requêtes longues ne bloquent pas l'API | Complexité de suivi, de retry et d'idempotence |
| Isolation par utilisateur partout | Sécurité multi-utilisateur | Chaque repository et chaque outil doivent la respecter |

### Modes de défaillance à surveiller

- **Un agent qui agit sans preuve** : une action est annoncée mais aucun événement persisté ne la confirme.
- **Un checkpoint confondu avec la base métier** : le thread reprend, mais les données affichées ne sont pas les bonnes.
- **Un service qui appelle un LLM directement** : la validation, le coût et l'audit disparaissent.
- **Un endpoint qui fait le travail d'un service** : la règle devient impossible à tester et à réutiliser.
- **Une autorisation uniquement côté mobile** : elle est contournable. L'autorisation doit être vérifiée côté serveur.

---

<a id="domaine"></a>
## 5. Le domaine

### Le modèle mental

OrgMe manipule un **parcours**, pas une liste de tâches. Le domaine peut se lire comme une chaîne :

```text
Objectif → Roadmap → Module → Activité → Ressource → Progression
```

| Concept | Question à laquelle il répond | Exemple |
|---|---|---|
| **Objectif** (`Goal`) | Que veut apprendre l'utilisateur, et pourquoi ? | « Maîtriser le deep learning en 12 semaines » |
| **Roadmap** | Quel est le chemin, dans quel ordre ? | Fondations → réseaux → CNN → transformers → projet |
| **Module / chapitre** | Quel bloc de compétence ? | « Rétropropagation » |
| **Activité** | Que fait-on concrètement, quand, combien de temps ? | Une séance de 90 minutes mardi 18 h |
| **Ressource** | Avec quoi apprend-on ? | Un cours, un article, un dépôt, une vidéo |
| **Progression** | Qu'est-ce qui est réellement maîtrisé ? | Quiz, notes, exercices, projet, révisions |
| **Révision de planning** | Pourquoi le plan a-t-il changé ? | Trois séances manquées → redistribution |

Le planning est une **projection** de ce domaine dans le temps. C'est pour cela qu'un simple calendrier ne suffit pas : il ne connaît ni les prérequis, ni les ressources, ni la maîtrise.

### Vue de conception — le parcours

![Classes du parcours OrgMe](uml/render/unified/Classes-v4-parcours.svg)

La vue complète du domaine est découpée en six classes : parcours, ressources, maîtrise, agents, continuité et social. Cette séparation évite un diagramme unique illisible et permet de discuter chaque frontière séparément.

### Ce que le domaine doit garantir

- **Un objectif appartient à un utilisateur.** Aucune ressource, conversation ou mémoire ne traverse cette frontière.
- **Une activité a un créneau, une durée et un statut.** Sans cela, l'optimiseur ne peut ni détecter un conflit ni replanifier.
- **Une ressource a une provenance et une date.** Un lien mort ou une source non datée n'est pas une ressource fiable.
- **Une progression mesure la maîtrise, pas seulement la complétion.** Cocher une case ne prouve rien ; un quiz, un exercice ou un projet laisse une trace.
- **Une révision de planning est explicable.** L'utilisateur doit pouvoir voir pourquoi une séance a été déplacée.

### Vues associées

| Question | Vue |
|---|---|
| Quels acteurs et quels cas d'usage ? | [`UseCases-v4-coeur.svg`](uml/render/unified/UseCases-v4-coeur.svg) |
| Quels composants et quelles dépendances ? | [`Components-v4.svg`](uml/render/unified/Components-v4.svg) |
| Comment les ressources sont-elles modélisées ? | [`Classes-v4-ressources.svg`](uml/render/unified/Classes-v4-ressources.svg) |
| Comment la maîtrise est-elle mesurée ? | [`Classes-v4-maitrise.svg`](uml/render/unified/Classes-v4-maitrise.svg) |
| Comment la continuité et la reprise sont-elles assurées ? | [`Classes-v4-continuite.svg`](uml/render/unified/Classes-v4-continuite.svg) |

---

<a id="parcours"></a>
## 6. Les parcours qui comptent

Trois parcours suffisent à comprendre le produit : **créer**, **replanifier**, **continuer hors-ligne**. Les deux premiers disposent d'une implémentation backend ; le troisième est une cible de conception clairement identifiée.

### 6.1 Créer un parcours depuis une conversation

**Intuition.** L'utilisateur ne remplit pas un formulaire de 40 champs. Il dit ce qu'il veut apprendre, son niveau, son temps disponible et ses contraintes. L'agent transforme cette conversation en structure.

**Diagramme.**

![Séquence — créer un parcours](uml/render/unified/Sequence-v4-creer-parcours.svg)

**Ce qui se passe.**

1. L'API reçoit l'objectif et le contexte.
2. Le service crée un run agentique et un `thread_id`.
3. L'agent décompose l'objectif en modules et activités.
4. Les ressources sont recherchées, filtrées et associées aux modules.
5. Le service valide la structure et la persiste.
6. Le mobile reçoit la roadmap et peut la planifier.

**Implémentation.** `app/api/v1/endpoints/roadmaps.py`, `app/services/learning_design.py`, `app/services/learning_designer_service.py`, `app/services/scheduling_service.py`, `app/services/tavily_research.py`.

**Limite.** La qualité du parcours dépend de la qualité des sources et du modèle. Une ressource non vérifiée doit rester visible comme telle, avec sa date et sa provenance.

### 6.2 Replanifier sans culpabiliser

**Intuition.** Aucun plan ne survit à la première semaine chargée. La bonne réaction n'est pas « tu as échoué », c'est « voici comment on redistribue ».

**Diagramme.**

![Séquence — replanifier](uml/render/unified/Sequence-v4-replanifier.svg)

**Ce qui se passe.**

1. Le système détecte les séances manquées ou les conflits.
2. Il calcule l'impact sur les prérequis et les échéances.
3. Il propose une révision : déplacer, alléger, fusionner ou reporter.
4. L'utilisateur approuve, ajuste ou refuse.
5. La révision est persistée avec sa raison.
6. Les rappels et le planning sont mis à jour.

**Implémentation.** `app/services/scheduling_service.py`, `app/db/models/schedule_revision.py`, `app/api/v1/endpoints/learning.py`, `app/api/v1/endpoints/calendar.py`.

**Trade-off.** Replanifier automatiquement est plus fluide, mais moins explicable. OrgMe privilégie une proposition visible et validable : l'utilisateur garde le dernier mot.

### 6.3 Continuer hors-ligne — cible de conception

**Intuition.** Le réseau n'est pas garanti : transport, zone blanche, données mobiles coûteuses. Le planning, les notes et les flashcards doivent rester lisibles sans connexion, puis se synchroniser.

**Diagramme.**

![Séquence — synchronisation hors-ligne](uml/render/unified/Sequence-v4-sync-hors-ligne.svg)

**État actuel.** La séquence et le modèle de continuité existent comme cible. L'application Android utilise aujourd'hui `DataStore` pour la session et les préférences, mais n'embarque pas encore de base locale Room ni de file de synchronisation. Il ne faut donc pas présenter l'offline comme acquis.

**Ce qu'il faudra garantir.** Une file d'opérations idempotentes, un conflit résolu de façon déterministe, et une trace visible de ce qui n'a pas encore été synchronisé.

---

<a id="backend"></a>
## 7. Le backend

### 7.1 Le cycle d'une requête agentique

```mermaid
%%{init: {'theme': 'base', 'themeVariables': {'primaryColor': '#EDE3D2', 'primaryTextColor': '#191512', 'primaryBorderColor': '#B0491E', 'lineColor': '#5A5147', 'secondaryColor': '#C9D8CC', 'tertiaryColor': '#E7C7B3', 'background': '#F7F1E7', 'fontFamily': 'Trebuchet MS'}}}%%
sequenceDiagram
    autonumber
    participant U as Utilisateur
    participant API as FastAPI
    participant S as Service métier
    participant G as Agent / LangGraph
    participant DB as PostgreSQL

    U->>API: POST /api/v1/agents/chat
    API->>API: authentifier + valider
    API->>S: créer le run
    S->>G: exécuter avec thread_id
    G->>G: planifier, appeler les outils
    alt action sensible
        G-->>API: interruption HITL
        API-->>U: demande d'approbation
        U->>API: approuver / refuser
        API->>G: reprendre depuis le checkpoint
    end
    G->>DB: checkpoint + résultats
    G-->>API: réponse ou événements
    API-->>U: JSON ou flux SSE
```

**À retenir.** Le `thread_id` seul ne garantit pas la reprise. Il faut un checkpointer configuré, et ce checkpointer ne remplace pas les tables métier.

### 7.2 Les couches du backend

| Dossier | Rôle | Exemples |
|---|---|---|
| `app/api/` | Endpoints REST et SSE | `auth.py`, `roadmaps.py`, `agents.py` |
| `app/services/` | Cas d'usage et règles métier | `learning_design.py`, `scheduling_service.py`, `memory_service.py` |
| `app/repositories/` | Accès aux données | `agent_repository.py`, `conversation_repository.py` |
| `app/db/` | Modèles SQLAlchemy et sessions | `models/goal.py`, `models/roadmap.py`, `models/resource.py` |
| `app/agents/` | Factory, registry, runtime, sous-agents | `factory/`, `runtime/`, `subagents/` |
| `app/capabilities/` | Outils, skills, permissions, HITL | `tools/`, `skills/`, `human_in_the_loop/` |
| `app/backends/` | Persistance des ressources agentiques | `state_backend.py`, `store_backend.py` |
| `app/models/` | Fournisseurs, routage et fallbacks LLM | `providers.py`, `routing.py`, `fallbacks.py` |
| `app/workers/` | Tâches Celery et tâches périodiques | `celery_app.py`, `tasks.py`, `schedules.py` |
| `app/observability/` | Traces, métriques, audit, évaluation | `tracing.py`, `metrics.py`, `audit.py` |

### 7.3 Mémoire, checkpoints et fichiers

| Élément | Ce qu'il conserve | Où il vit | Erreur classique |
|---|---|---|---|
| État d'exécution | Le point courant du graphe | Checkpoint LangGraph | Croire qu'un `thread_id` suffit |
| Mémoire de conversation | Le contexte d'un échange | PostgreSQL / Store | La confondre avec la mémoire long terme |
| Mémoire long terme | Ce qui doit survivre entre conversations | Store / pgvector | La rendre invisible à l'utilisateur |
| Fichiers de l'agent | Les fichiers de travail | Backend DeepAgents | Les confondre avec les fichiers utilisateur |
| Documents utilisateur | Les imports et leurs analyses | Stockage applicatif | Les exposer sans isolation |
| Données métier | Objectifs, parcours, activités, progrès | PostgreSQL | Les mettre dans le checkpoint |

### 7.4 Asynchrone et fiabilité

Les opérations longues — analyse de documents, génération de roadmap, recherche de ressources — ne doivent pas bloquer une requête HTTP.

- **Celery + Redis** exécutent les tâches longues.
- **Celery Beat** déclenche les tâches périodiques.
- **L'outbox** découple l'écriture métier de la publication d'événements.
- **Le HITL fail-closed** interrompt les actions sensibles et exige une décision explicite.
- **L'idempotence** empêche qu'un retry produise deux effets.

### 7.5 Sécurité et isolation

OrgMe est multi-utilisateur par conception. Les invariants sont :

- chaque requête est authentifiée et rattachée à un utilisateur ;
- chaque repository filtre par utilisateur ;
- chaque outil reçoit des permissions explicites ;
- les tokens de calendrier sont chiffrés au repos et jamais renvoyés en clair ;
- les actions sensibles sont auditées ;
- les secrets vivent dans `.env` ou un gestionnaire de secrets, jamais dans le code ;
- `OIDC_DEV_LOGIN` est ignoré en production et ne doit servir qu'au développement local.

### 7.6 Modèles de langage

Le registre de fournisseurs est construit sans appel réseau au démarrage. Le routeur choisit un modèle selon la capacité demandée (`tools`, `vision`, `transcription`), la disponibilité d'une clé, la préférence utilisateur, puis la latence et la fiabilité. En cas d'échec, les fallbacks mettent le fournisseur en quarantaine et essaient le suivant.

Sans aucune clé de fournisseur, un modèle déterministe hors ligne permet aux tests de tourner. En production, l'absence de clé produit une erreur `503 model_unavailable` : OrgMe ne simule pas une réponse à la place du modèle.

---

<a id="mobile"></a>
## 8. L'application mobile

### Une application, cinq destinations

| Destination | Rôle | Ce que l'utilisateur y fait |
|---|---|---|
| **Accueil** | Tableau de bord | Voir l'élan de la semaine, les objectifs actifs, les séances, les notifications |
| **Assistant** | Conversation agentique | Demander un parcours, poser une question, approuver une action |
| **Planning** | Agenda | Lire et ajuster les séances, repérer les conflits |
| **Apprentissage** | Parcours et ressources | Suivre les modules, les ressources et la progression |
| **Profil** | Compte et préférences | Gérer la session, les rappels, les couleurs et les réglages |

### Architecture mobile

```text
Compose UI → ViewModel → Repository → Retrofit / OkHttp → API OrgMe
                    ↘ DataStore (session, préférences)
                    ↘ Notifications locales
```

| Couche | Choix | Pourquoi |
|---|---|---|
| UI | Jetpack Compose + Material 3 | UI déclarative, thèmes clair/sombre, adaptabilité téléphone/tablette |
| État | `MakeMeLearnViewModel` + `StateFlow` | Un état unique, testable, survit aux recompositions |
| Réseau | Retrofit + Moshi + OkHttp | API typée, intercepteurs, gestion du token |
| Session | DataStore Preferences | Token, utilisateur, challenge OIDC |
| Markdown | Markwon | Réponses d'agent lisibles |
| Images | Coil | Aperçus de ressources |
| Notifications | Notifications Android | Rappels et messages |

### Authentification

Deux parcours coexistent :

1. **OIDC Authorization Code + PKCE** — le parcours recommandé. Le navigateur système ouvre l'écran du fournisseur, puis l'application reçoit le code via le deep link `com.aistudio.makemelearn.xkrmqp:/oauth2redirect`.
2. **Dev login par e-mail** — uniquement en développement (`APP_ENV=development` et `OIDC_DEV_LOGIN=true`). Il crée ou retrouve un utilisateur sans mot de passe. Il est ignoré en production.

> **Attention.** Le dev login est un raccourci de développement, pas un mécanisme de production. Une URL de tunnel public expose l'API à toute personne qui la connaît. Pour un usage réel, activez OIDC et désactivez le dev login.

### Adresse du backend

L'application de développement pointe vers une seule constante : `DynamicServerClient.DEFAULT_BASE_URL`. Pour un émulateur Android, la valeur classique est `http://10.0.2.2:8000/`. Pour un téléphone physique, utilisez l'URL d'un tunnel ou l'adresse LAN de la machine, puis reconstruisez l'APK. L'application ne propose pas de champ « adresse du serveur » : c'est un choix de configuration, pas une option utilisateur.

### Construire l'application

```powershell
cd Mobile-MakeMeLearn
# Ouvrir le dossier dans Android Studio, puis Run.
# En ligne de commande, avec Gradle 9.3.1 :
gradle :app:assembleDebug
```

L'APK est généré dans `Mobile-MakeMeLearn/app/build/outputs/apk/debug/app-debug.apk`.

---

<a id="identite"></a>
## 9. Identité visuelle

L'interface emprunte au **carnet d'atelier** plutôt qu'au tableau de bord SaaS : papier chaud, encre espresso, annotations terracotta, vert sauge pour la progression, or pour l'attention. L'ornement reste au service de la lisibilité.

| Rôle | Couleur | Usage |
|---|---|---|
| Fond papier | `#E5D9C7` | Surface principale |
| Carte vélin | `#EDE3D2` | Cartes, panneaux, zones de lecture |
| Encre | `#191512` | Texte principal |
| Terracotta | `#B0491E` | Accent, action, marque |
| Sauge | `#47634E` | Progression, état positif |
| Or | `#9E6418` | Attention, rappel |
| Espresso | `#120E0C` | Thème sombre |

**Typographie.** Une serif éditoriale pour les titres, une sans lisible pour le corps, une mono pour les chiffres et le code. Les trois familles sont embarquées dans l'application (`Fraunces`, `Instrument Sans`, `JetBrains Mono`).

**Règle de design.** Une couleur ne décore jamais un état qu'elle ne signifie pas. Le terracotta indique l'action ou l'identité ; la sauge indique la progression ; l'or indique l'attention. Le reste doit rester calme.

---

<a id="stack"></a>
## 10. Stack technique

| Domaine | Technologie | Rôle |
|---|---|---|
| API | FastAPI, Pydantic, Uvicorn | REST, validation, SSE |
| Agents | DeepAgents, LangGraph, LangChain | Orchestration, état, outils, reprise |
| Modèles | OpenAI, Gemini, Groq, NVIDIA, OpenRouter, Cloudflare | Routage et fallbacks |
| Données | PostgreSQL + pgvector, SQLAlchemy, Alembic | Données métier, recherche vectorielle, migrations |
| Asynchrone | Redis, Celery, Celery Beat | Files, workers, tâches périodiques |
| Fichiers | Stockage local, backend S3/MinIO prévu | Imports, analyses, exports |
| Mobile | Kotlin, Jetpack Compose, Material 3 | Application Android |
| Réseau mobile | Retrofit, Moshi, OkHttp | Client API typé |
| Session mobile | DataStore Preferences | Token, utilisateur, préférences |
| Diagrammes | PlantUML + SVG | Sources et rendus de conception |
| Observabilité | Traces internes, audit, métriques, LangSmith | Suivi des runs, coûts, erreurs, qualité |

---

<a id="structure"></a>
## 11. Structure du dépôt

```text
OrgMe/
├── Agentic-MakeMeLearn/           # Backend FastAPI + agents
│   ├── app/
│   │   ├── api/                   # Endpoints REST / SSE
│   │   ├── agents/                # Factory, runtime, sous-agents
│   │   ├── capabilities/          # Outils, skills, permissions, HITL
│   │   ├── services/              # Cas d'usage métier
│   │   ├── repositories/          # Accès aux données
│   │   ├── db/                    # Modèles SQLAlchemy
│   │   ├── models/                # Fournisseurs et routage LLM
│   │   ├── workers/               # Celery
│   │   └── observability/         # Traces, métriques, audit
│   ├── migrations/                # Alembic
│   ├── tests/                     # Unit, intégration, agents, sécurité
│   ├── deployment/                # Docker et exploitation
│   ├── resources/                 # Skills, mémoires, templates
│   ├── docker-compose.yml
│   └── README.md
│
├── Mobile-MakeMeLearn/            # Application Android
│   └── app/src/main/java/com/example/
│       ├── data/                  # Réseau, modèles, dépôt, préférences
│       └── ui/                    # Écrans, composants, thème, ViewModel
│
├── uml/                           # Sources PlantUML + rendus SVG/PNG
├── README.md
└── LICENSE
```

Les dossiers d'outillage local, les caches, les environnements virtuels et les artefacts d'éditeur ne sont pas documentés ici : ils ne font pas partie du produit.

---

<a id="demarrage"></a>
## 12. Démarrage rapide

### Prérequis

- Docker Engine avec Docker Compose.
- Python 3.11+ pour le développement natif.
- Android Studio et un JDK compatible pour l'application mobile.
- Une clé d'au moins un fournisseur de modèles (OpenAI, Gemini, Groq, etc.).
- Facultatif : une clé Tavily pour la recherche de ressources.

### Backend avec Docker Compose

```powershell
cd Agentic-MakeMeLearn
if (-not (Test-Path .env)) { Copy-Item .env.docker.example .env }
# Renseigner SECRET_KEY, POSTGRES_PASSWORD et la clé du fournisseur dans .env
docker compose up -d --build
docker compose ps
Invoke-RestMethod http://127.0.0.1:8000/health
```

La documentation interactive est disponible sur `http://127.0.0.1:8000/docs`.

**Si les ports sont déjà occupés** (PostgreSQL ou Redis natifs sur la machine), surchargez les ports hôtes :

```powershell
$env:POSTGRES_PORT = "55432"
$env:REDIS_PORT = "56379"
$env:API_PORT = "8000"
docker compose up -d --build
```

Ces variables ne changent que les ports exposés sur l'hôte. À l'intérieur du réseau Compose, les services continuent d'utiliser `postgres:5432` et `redis:6379`.

### Backend en développement natif

```powershell
cd Agentic-MakeMeLearn
python -m venv venv
.\venv\Scripts\Activate.ps1
pip install -e ".[dev]"
uvicorn app.main:app --reload
```

Pour les tâches longues, démarrer un worker Celery dans un second terminal :

```powershell
.\venv\Scripts\python.exe scripts\dev_worker.py
```

### Mobile

1. Ouvrir `Mobile-MakeMeLearn` dans Android Studio.
2. Vérifier `DynamicServerClient.DEFAULT_BASE_URL` : `http://10.0.2.2:8000/` pour l'émulateur, l'URL du tunnel ou du serveur pour un téléphone.
3. Lancer l'application sur un émulateur ou un appareil.
4. Se connecter avec OIDC, ou avec le dev login si `APP_ENV=development` et `OIDC_DEV_LOGIN=true`.

### Tunnel public pour tester depuis un téléphone

Le service `ngrok` de Compose expose l'API derrière un tunnel. Il nécessite un jeton et une URL réservée :

```env
NGROK_AUTHTOKEN=...
NGROK_URL=https://votre-domaine.ngrok-free.dev
```

Puis :

```powershell
docker compose up -d ngrok
```

Le tableau de bord local est sur `http://127.0.0.1:4040`. L'URL publique doit être reportée dans `DynamicServerClient.DEFAULT_BASE_URL` avant de reconstruire l'APK.

> **Sécurité.** Un tunnel public rend l'API joignable par toute personne qui connaît l'URL. Gardez `OIDC_DEV_LOGIN=true` uniquement en développement, et fermez le tunnel après les tests.

---

<a id="configuration"></a>
## 13. Configuration

Le backend lit sa configuration depuis `.env`. Le fichier `.env` n'est jamais versionné ; `.env.example` et `.env.docker.example` documentent les variables attendues.

| Variable | Rôle | Remarque |
|---|---|---|
| `APP_ENV` | Environnement | `development`, `test` ou `production` |
| `DEBUG` | Mode debug | À désactiver en production |
| `SECRET_KEY` | Signature des tokens | Générer une valeur aléatoire longue |
| `POSTGRES_PASSWORD` | Mot de passe PostgreSQL | Obligatoire pour Compose |
| `DATABASE_URL` | Connexion SQLAlchemy | `postgresql+asyncpg://...` |
| `CHECKPOINT_DATABASE_URL` | Connexion des checkpoints LangGraph | Distincte de l'URL applicative si besoin |
| `REDIS_URL` | Broker Celery et cache | `redis://...` |
| `OPENAI_API_KEY` | Fournisseur de modèles | Au moins une clé est nécessaire |
| `TAVILY_API_KEY` | Recherche de ressources | Facultatif selon les fonctionnalités |
| `OIDC_ENABLED` | Active OIDC | `true` pour le parcours navigateur |
| `OIDC_ISSUER` | Fournisseur OIDC | URL de l'émetteur |
| `OIDC_CLIENT_ID` | Client OIDC | Public ou confidentiel selon le provider |
| `OIDC_REDIRECT_URI` | Deep link de retour | Doit correspondre à l'application |
| `OIDC_DEV_LOGIN` | Login e-mail de développement | Ignoré en production |
| `ACCESS_TOKEN_TTL_SECONDS` | Durée du token | 28 800 s par défaut |
| `NGROK_AUTHTOKEN` | Jeton du tunnel | Facultatif, pour les tests mobile |
| `NGROK_URL` | URL publique réservée | Facultatif |

**Règle.** Ne jamais committer `.env`, un jeton, une clé de fournisseur ou un mot de passe. Les secrets de production doivent venir d'un gestionnaire de secrets, pas d'un fichier partagé.

---

<a id="api"></a>
## 14. Surface API

Toutes les routes sont préfixées par `/api/v1`. La documentation OpenAPI complète est exposée sur `/docs`.

| Préfixe | Rôle |
|---|---|
| `/auth` | Configuration OIDC, échange de code, dev login, session courante |
| `/users` | Inscription et compte |
| `/goals` | Objectifs d'apprentissage |
| `/roadmaps` | Génération, lecture et planification des parcours |
| `/learning` | Activités, progression et révisions |
| `/files` | Upload, lecture et ouverture des ressources |
| `/documents` | Analyse des documents |
| `/conversations` | Fils et messages |
| `/agents` | Chat, runs, streaming, annulation, approbations |
| `/calendar` | Événements, import/export ICS, révisions |
| `/calendar/connections` | Connexions Google/Outlook par utilisateur |
| `/notifications` | Liste, compteur non lu, marquage lu |
| `/memory` | Mémoire durable, recherche, suppression |
| `/preferences` | Préférences utilisateur |
| `/evaluation` | Rapport d'évaluation |
| `/observability` | Métriques et audit |

**Conventions.** Les dates et identifiants sont échangés au format ISO. Les énumérations backend sont conservées dans les modèles et traduites au bord de l'interface. Les erreurs d'authentification ne doivent pas être confondues avec une session expirée : un `401` peut signifier « non authentifié », pas « session terminée ».

---

<a id="qualite"></a>
## 15. Qualité, sécurité et limites

### Tests

```powershell
cd Agentic-MakeMeLearn
docker compose exec postgres createdb -U postgres agentic_test
docker compose exec postgres createdb -U postgres agentic_migration_test
$env:TEST_DATABASE_URL = "postgresql+asyncpg://postgres:VOTRE_MOT_DE_PASSE@localhost:5432/agentic_test"
$env:MIGRATION_TEST_DATABASE_URL = "postgresql+asyncpg://postgres:VOTRE_MOT_DE_PASSE@localhost:5432/agentic_migration_test"
uv run pytest
```

Les tests couvrent les unités, les intégrations, les agents, les backends, la sécurité et les endpoints. Ils vérifient notamment le choix d'outil, le respect des permissions, la reprise après interruption et la qualité des réponses.

### Invariants de sécurité

- **Isolation utilisateur** : chaque ressource est filtrée par propriétaire.
- **Autorisation serveur** : une validation frontend ne suffit jamais.
- **HITL fail-closed** : une action sensible non approuvée ne s'exécute pas.
- **Audit** : les actions sensibles laissent une trace persistée.
- **Secrets** : jamais dans le code, jamais dans un log.
- **Dev login** : jamais en production.

### État observable

| Capacité | État | Preuve |
|---|---|---|
| API REST, base, migrations, isolation utilisateur | Implémenté | `app/api/v1/router.py`, `migrations/versions/` |
| Agents DeepAgents, outils et permissions | Implémenté | `app/agents/factory/`, `app/capabilities/` |
| Mémoire long terme durable | Implémenté | `app/db/models/memory.py`, `app/services/memory_service.py` |
| HITL fail-closed et checkpointer durable | Implémenté | `app/agents/runtime/interrupts.py`, `checkpointer.py` |
| Streaming SSE, annulation, audit, évaluation | Implémenté | `app/agents/runtime/events.py`, `app/services/evaluation_service.py` |
| Pédagogie et parcours générés par LLM | Implémenté | `app/services/learning_design.py` |
| Synchronisation hors-ligne mobile | Cible | séquence et modèle de continuité, pas de Room/queue locale |
| Recherche web profonde et exécution de code sandbox | Partiel / cible | service de recherche présent, exposition comme outil d'agent à vérifier |
| Mémoire sémantique par embeddings, MCP, sandbox | Cible | pas de module source correspondant |

Cette table est volontairement datée et vérifiable. Elle ne remplace pas le README backend, qui reste la référence détaillée pour l'état d'implémentation.

### Limites assumées

- Un LLM peut produire une ressource obsolète ou un parcours imparfait. La vérification des sources et la validation humaine font partie du produit, pas de l'option.
- Le coût d'une recherche profonde multi-agent n'est pas nul. Les tâches lourdes doivent rester asynchrones et quota-ables.
- L'offline complet n'est pas encore livré. Le produit ne doit pas le promettre avant que la file de synchronisation et la résolution de conflits existent.
- Les données de bien-être (fatigue, humeur, sommeil) sont sensibles et exigent un consentement explicite, une durée de conservation et une suppression facile.

---

<a id="documentation"></a>
## 16. Documentation

| Document | Contenu |
|---|---|
| [`Agentic-MakeMeLearn/README.md`](Agentic-MakeMeLearn/README.md) | Architecture détaillée du backend, agents, mémoire, sécurité, commandes |
| [`Agentic-MakeMeLearn/deployment/docker/README.md`](Agentic-MakeMeLearn/deployment/docker/README.md) | Déploiement Docker Compose, secrets, vérification |
| [`Mobile-MakeMeLearn/README.md`](Mobile-MakeMeLearn/README.md) | Conventions de représentation et lancement de l'application |
| [`uml/README.md`](uml/README.md) | Index des 17 vues PlantUML et commandes de rendu |

Les guides de référence locaux utilisés pendant la conception ne sont pas versionnés : ce README et les diagrammes du dépôt doivent rester suffisants pour comprendre et démarrer le projet.

---

<a id="licence"></a>
## 17. Licence

Ce dépôt est **propriétaire**. Voir [`LICENSE`](LICENSE) pour les conditions exactes. Toute copie, modification, publication ou distribution hors autorisation écrite est interdite.

---

<div align="center">
  <sub>OrgMe — apprendre, planifier, maîtriser.</sub><br />
  <sub>Construit avec FastAPI, DeepAgents, LangGraph et Jetpack Compose.</sub>
</div>
