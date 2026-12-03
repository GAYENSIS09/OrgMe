# Manifestes Kubernetes

Application des manifestes (depuis la racine du dépôt) :

```powershell
kubectl apply -f deployment/kubernetes/configmap.yaml
kubectl apply -f deployment/kubernetes/api-deployment.yaml
kubectl apply -f deployment/kubernetes/api-service.yaml
kubectl apply -f deployment/kubernetes/worker-deployment.yaml
kubectl apply -f deployment/kubernetes/worker-service.yaml
kubectl apply -f deployment/kubernetes/hpa.yaml
```

## Secret externe obligatoire

Aucun `Secret` n'est versionné ici. Les déploiements référencent un Secret
externe nommé `agentic-make-me-learn-secrets`, à provisionner via un gestionnaire
de secrets (Sealed Secrets, External Secrets Operator, coffre d'entreprise, etc.).

Clés attendues :

- `SECRET_KEY`
- `DATABASE_URL`
- `REDIS_URL`
- `STORAGE_ACCESS_KEY`
- `STORAGE_SECRET_KEY`
- `OPENAI_API_KEY` (optionnelle)
- `GEMINI_API_KEY` (optionnelle)
- `GROQ_API_KEY` (optionnelle)
- `NVIDIA_API_KEY` (optionnelle)
- `OPENROUTER_API_KEY` (optionnelle)
- `CLOUDFLARE_API_KEY` (optionnelle)
- `CLOUDFLARE_ACCOUNT_ID` (optionnelle)

Les valeurs ne doivent jamais être committées, ni dans un manifeste, ni dans un
fichier de configuration.
