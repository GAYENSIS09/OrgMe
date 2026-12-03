# Déploiement Docker Compose

Docker Compose démarre l'API FastAPI, PostgreSQL avec pgvector, Redis, le worker
Celery et Celery Beat. Les migrations sont appliquées avant le démarrage de
l'API et des workers. Les données PostgreSQL, Redis et les fichiers téléversés
sont conservés dans des volumes Docker.

## Prérequis

- Docker Engine avec le plugin Docker Compose.
- Une clé d'au moins un fournisseur de modèles configuré dans l'application.
- Pour un serveur accessible sur Internet, un nom de domaine et un proxy HTTPS
  installé sur l'hôte devant le port local de l'API.

## Installation

Depuis la racine du dépôt :

```powershell
if (-not (Test-Path .env)) { Copy-Item .env.docker.example .env }
```

Si `.env` existe déjà, le conserver et y renseigner les variables décrites dans
`.env.docker.example`; ne pas remplacer ses paramètres ou secrets existants.

Générer deux valeurs différentes pour `SECRET_KEY` et `POSTGRES_PASSWORD`
(exécuter la commande deux fois dans PowerShell) :

```powershell
$rng = [System.Security.Cryptography.RandomNumberGenerator]::Create()
$bytes = New-Object byte[] 32
$rng.GetBytes($bytes)
[BitConverter]::ToString($bytes).Replace("-", "").ToLowerInvariant()
```

Renseigner ces valeurs ainsi que la clé du fournisseur de modèles dans `.env`,
puis lancer l'application :

```powershell
docker compose up -d --build
docker compose ps
docker compose logs -f api
```

L'API est disponible localement sur `http://localhost:8000`; sa documentation
est à `http://localhost:8000/docs`. Sur un serveur distant, configurer le proxy
HTTPS de l'hôte pour joindre `127.0.0.1:8000`. L'API, PostgreSQL et Redis ne sont
pas exposés directement à Internet.

Les connexions à OpenAI, Gemini, Tavily et aux autres intégrations restent des
services externes : leurs clés doivent être fournies dans `.env`; elles ne sont
pas embarquées dans les images.

## Mise à jour

Récupérer la nouvelle version du code puis exécuter :

```powershell
docker compose up -d --build
```

Le service de migration applique les migrations avant de remettre l'API et les
workers en route. Pour arrêter les conteneurs sans supprimer les données :

```powershell
docker compose down
```

Ne pas ajouter `-v` à cette commande sauf si la suppression des volumes et des
données est voulue.

## Vérification

```powershell
Invoke-RestMethod http://localhost:8000/health
docker compose logs --tail=100 migrate api worker beat
```

Le stockage applicatif est le système de fichiers partagé entre l'API et le
worker. MinIO/S3 n'est pas démarré : le backend S3 n'est pas encore implémenté.
